"""Bounded generative tests; no process launch, network or mining."""
import json
import math
from hypothesis import given, settings, strategies as st
import pytest
from obelisco.validation import strict_json
from obelisco.rewards import amount, xmr, MAX_ATOMIC
from obelisco.session import TRANSITIONS

settings.register_profile("ci", max_examples=100, derandomize=True, deadline=None, database=None)
settings.load_profile("ci")
scalar = st.one_of(st.none(), st.booleans(), st.integers(min_value=-(10**30),max_value=10**30),
                   st.floats(allow_nan=False,allow_infinity=False),st.text(max_size=64))
values = st.recursive(scalar,lambda children: st.one_of(st.lists(children,max_size=6),
                      st.dictionaries(st.text(max_size=20),children,max_size=6)),max_leaves=24)

@given(values)
def test_json_roundtrip(value):
    assert strict_json(json.dumps(value,allow_nan=False)) == value

@given(st.text(max_size=40),scalar,scalar)
def test_duplicate_key_always_rejected(key,a,b):
    encoded = json.dumps(key)
    with pytest.raises(ValueError):
        strict_json("{"+encoded+":"+json.dumps(a)+","+encoded+":"+json.dumps(b)+"}")

@given(st.integers(min_value=1,max_value=100))
def test_explicit_nesting_boundary(depth):
    text="["*depth+"0"+"]"*depth
    if depth > 64:
        with pytest.raises(ValueError):
            strict_json(text)
    else:
        assert strict_json(text) is not None

@given(st.text(alphabet='[]{}"\\',max_size=200))
def test_brackets_inside_strings(text):
    assert strict_json(json.dumps(text)) == text

@given(st.integers(min_value=0,max_value=MAX_ATOMIC))
def test_atomic_precision(n):
    from decimal import Decimal
    assert Decimal(xmr(amount(str(n))))*Decimal(10**12)==n

@given(st.integers(min_value=309,max_value=10000))
def test_nonfinite_exponent_rejected(exp):
    with pytest.raises(ValueError):
        strict_json("1e"+str(exp))

@given(st.floats(allow_nan=False,allow_infinity=False))
def test_finite_float_roundtrip(n):
    assert math.isfinite(strict_json(json.dumps(n)))
    assert strict_json(json.dumps(n)) == n

def test_terminal_states_have_no_outgoing_transition():
    for state in ("stopped","failed","unknown"):
        assert TRANSITIONS[state]==set()
