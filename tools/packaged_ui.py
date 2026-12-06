"""Browser acceptance for the verified analysis package, not the checkout UI."""
import hashlib
import json
import queue
import re
import subprocess
import threading
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

def check_browser(prefix, root, workspace, evidence, variant, logo_sha):
    evidence=Path(evidence).resolve()
    evidence.mkdir(parents=True,exist_ok=True)
    cmd=[str(prefix[0]),"-X","utf8",*[str(x) for x in prefix[1:]],
         "--workspace",str(workspace),"start","--port","0"]
    # Only the already verified, analysis-only application is launched.
    with subprocess.Popen(cmd,cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                          text=True,encoding="utf-8",errors="replace") as process:
        ready=queue.Queue(maxsize=1)
        def first_line():
            ready.put(process.stdout.readline())
            # Drain output to avoid blocking the subprocess.
            for _ in process.stdout:
                pass
        reader=threading.Thread(target=first_line,daemon=True)
        reader.start()
        try:
            line=ready.get(timeout=30)
            match=re.fullmatch(r"Obelisco Research Web: (http://127\.0\.0\.1:[0-9]+) \| Ctrl\+C para cerrar\.\s*",line)
            if not match:
                raise RuntimeError("Packaged server did not announce a local origin.")
            origin=match.group(1)
            with sync_playwright() as p:
                browser=p.chromium.launch(headless=True)
                try:
                    context=browser.new_context(viewport={"width":1280,"height":800},accept_downloads=True)
                    external=[]
                    def local_only(route):
                        parsed=urlsplit(route.request.url)
                        if parsed.scheme=="http" and parsed.netloc==urlsplit(origin).netloc:
                            route.continue_()
                        else:
                            external.append(parsed.scheme)
                            route.abort()
                    context.route("**/*",local_only)
                    page=context.new_page()
                    errors=[]
                    page.on("pageerror",lambda error:errors.append(str(error)))
                    page.goto(origin,wait_until="domcontentloaded")
                    logo=page.get_by_role("img",name="Logotipo Obelisco Crypto Mining dorado")
                    expect(logo).to_be_visible()
                    expect(logo).to_have_js_property("naturalWidth",300)
                    logo_response=context.request.get(origin+"/brand-gold.webp")
                    assert logo_response.ok
                    assert hashlib.sha256(logo_response.body()).hexdigest()==logo_sha
                    assert page.evaluate("getComputedStyle(document.body).backgroundColor")=="rgb(11, 13, 17)"
                    expect(page.locator("#modules button")).to_have_count(12)
                    expect(page.locator("#dashboard")).to_be_visible()
                    expect(page.locator("#live-hashrate")).to_have_text("—")
                    page.screenshot(path=str(evidence/(variant+"-workspace.png")))
                    page.locator('button[data-task="hardware"]').click()
                    page.get_by_role("button",name="Ejecutar análisis").click()
                    expect(page.locator("#status")).to_have_text("Informe guardado localmente.",timeout=45000)
                    expect(page.locator("#metrics")).to_contain_text("Potencia actual de pared")
                    expect(page.locator("#metrics")).to_contain_text("Sin medición")
                    expect(page.locator("#metrics")).to_contain_text("Observado UTC")
                    page.locator("#overview").click()
                    expect(page.locator("#hardware-kpis")).to_contain_text("Observado UTC")
                    expect(page.locator("#live-hashrate")).to_have_text("—")
                    page.screenshot(path=str(evidence/(variant+"-hardware.png")))
                    page.locator('button[data-task="rewards"]').click()
                    page.get_by_role("button",name="Ejecutar análisis").click()
                    expect(page.locator("#status")).to_have_text("Informe guardado localmente.",timeout=45000)
                    expect(page.locator("#provenance")).to_contain_text("synthetic")
                    expect(page.locator("#provenance")).to_contain_text("No autoriza minería")
                    with page.expect_download() as download:
                        page.get_by_role("button",name="Exportar JSON").click()
                    output=root/"ui-export.json"
                    download.value.save_as(output)
                    report=json.loads(output.read_text(encoding="utf-8"))
                    assert report["source"]=="synthetic"
                    assert report["operational_authorization"] is False
                    assert report["result"]["wallet_balance_xmr"] is None
                    page.screenshot(path=str(evidence/(variant+"-desktop.png")))
                    row=page.locator("#history tr").filter(has_text="Centro de recompensas").first
                    # The history label may differ by version; use the unique fresh report.
                    if row.count()==0:
                        row=page.locator("#history tr").first
                    expect(row).to_be_visible()
                    row.get_by_role("button",name="Abrir").click()
                    expect(page.locator("#status")).to_have_text("Informe abierto.")
                    page.set_viewport_size({"width":390,"height":844})
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                    page.screenshot(path=str(evidence/(variant+"-mobile.png")),full_page=True)
                    assert not errors,errors
                    assert not external,external
                    context.close()
                finally:
                    browser.close()
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=10)
            reader.join(timeout=5)
