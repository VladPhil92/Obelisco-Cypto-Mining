"""Real browser tests for the local read-only research console."""
import json
import shutil
import threading
from pathlib import Path
from urllib.parse import urlsplit
import pytest
from playwright.sync_api import sync_playwright, expect
from obelisco.web import LocalServer
from obelisco.workbench import TASKS

@pytest.fixture(scope="module")
def server(tmp_path_factory):
    workspace=tmp_path_factory.mktemp("browser-workspace")
    shutil.copytree(Path("experiments"),workspace/"experiments")
    with LocalServer(workspace,0) as instance:
        worker=threading.Thread(target=instance.serve_forever)
        worker.start()
        try:
            yield instance
        finally:
            instance.shutdown()
            worker.join(timeout=10)

@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        engine=p.chromium.launch(headless=True)
        try:
            yield engine
        finally:
            engine.close()

@pytest.fixture
def page(browser,server):
    context=browser.new_context(accept_downloads=True,viewport={"width":1280,"height":800})
    def local_only(route):
        url=urlsplit(route.request.url)
        if url.scheme=="http" and url.netloc==server.host:
            route.continue_()
        else:
            route.abort()
    context.route("**/*",local_only)
    page=context.new_page()
    errors=[]
    page.on("pageerror",lambda error:errors.append(str(error)))
    page.goto(server.origin,wait_until="domcontentloaded")
    expect(page.locator("#modules button")).to_have_count(len(TASKS))
    try:
        yield page
        assert errors==[], errors
    finally:
        context.close()

@pytest.mark.parametrize("task",list(TASKS))
def test_all_modules_render(page,task):
    page.locator(f'button[data-task="{task}"]').click()
    page.get_by_role("button",name="Ejecutar análisis").click()
    expect(page.locator("#status")).to_have_text("Informe guardado localmente.",timeout=45000)
    expect(page.locator("#export")).to_be_enabled(timeout=45000)
    expect(page.locator("#summary")).to_contain_text("no autoriza minería")
    expect(page.locator("#metrics .metric").first).to_be_visible()
    page.locator("#raw summary").click()
    expect(page.locator("#json")).to_contain_text('"operational_authorization": false')
    report=json.loads(page.locator("#json").inner_text())
    assert report["task"]==task
    assert report["operational_authorization"] is False

def test_rewards_exact_strings_and_export(page,tmp_path):
    page.locator('button[data-task="rewards"]').click()
    page.get_by_role("button",name="Ejecutar análisis").click()
    expect(page.locator("#status")).to_have_text("Informe guardado localmente.",timeout=45000)
    expect(page.locator("#metrics")).to_contain_text("0.005000000000")
    with page.expect_download() as download:
        page.get_by_role("button",name="Exportar JSON").click()
    target=tmp_path/"report.json"
    download.value.save_as(target)
    report=json.loads(target.read_text(encoding="utf-8"))
    assert report["result"]["wallet_balance_xmr"] is None
    assert report["result"]["verified_on_chain"] is False

def test_invalid_import_has_visible_error(page):
    page.locator('button[data-task="twin"]').click()
    page.locator("#upload").check()
    page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b'{"schema":1,"schema":2}'})
    page.get_by_role("button",name="Ejecutar análisis").click()
    expect(page.locator("#status")).to_contain_text("Entrada inválida",timeout=15000)

def test_history_can_reopen(page):
    page.locator('button[data-task="algorithms"]').click()
    page.get_by_role("button",name="Ejecutar análisis").click()
    expect(page.locator("#status")).to_have_text("Informe guardado localmente.",timeout=15000)
    expect(page.locator("#run")).to_be_enabled()
    row=page.locator("#history tr").filter(has_text="Catálogo de algoritmos").first
    expect(row).to_be_visible()
    row.get_by_role("button",name="Abrir").click()
    expect(page.locator("#status")).to_have_text("Informe abierto.")
    expect(page.locator("#metrics")).to_contain_text("Algoritmos")

def test_narrow_view_keyboard(page):
    page.set_viewport_size({"width":390,"height":844})
    button=page.locator('button[data-task="algorithms"]')
    button.focus()
    button.press("Enter")
    expect(page.locator("#title")).to_have_text("Catálogo de algoritmos")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")


def test_brand_identity_and_local_image(page):
    logo=page.get_by_role("img",name="Logotipo Obelisco Crypto Mining dorado")
    expect(logo).to_be_visible()
    expect(logo).to_have_js_property("naturalWidth",300)
    assert page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(11, 13, 17)"
    assert page.evaluate("getComputedStyle(document.querySelector('section')).backgroundColor") == "rgb(21, 26, 33)"
    page.set_viewport_size({"width":390,"height":844})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")

def test_dashboard_market_provenance(page):
    expect(page.locator("#dashboard")).to_be_visible()
    expect(page.locator("#live-hashrate")).to_have_text("—")
    page.locator('[data-open="market"]').click()
    expect(page.locator("#lab")).to_be_visible()
    page.get_by_role("button",name="Ejecutar análisis").click()
    expect(page.locator("#status")).to_have_text("Informe guardado localmente.",timeout=45000)
    expect(page.locator("#run")).to_be_enabled()
    page.locator("#overview").click()
    expect(page.locator("#dashboard")).to_be_visible()
    expect(page.locator("#market-caption")).to_contain_text("synthetic")
    expect(page.locator("#market-kpis")).to_contain_text("XMR/COP")
    expect(page.locator("#market-chart svg")).to_be_visible()
    expect(page.locator("#live-hashrate")).to_have_text("—")
    page.set_viewport_size({"width":390,"height":844})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
