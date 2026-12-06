import unittest
from obelisco.dashboard import view,numeric,UNKNOWN

def data():
    return {"hardware":{"cpu":"Example CPU","logical_cpus":8,"ram_gib":7.65,
                        "os":"Windows","architecture":"AMD64"},
            "instrumentation":{"display_adapters":[],"cpu_temperature_channels":[],
                               "observed_at_utc":"2026-12-06T12:00:00Z"},
            "external_meter":None}

class DashboardTests(unittest.TestCase):
    def test_unknown_is_not_zero(self):
        model=view(data())
        self.assertEqual(model["cards"]["temperature"],UNKNOWN)
        self.assertEqual(model["cards"]["power"],UNKNOWN)
        self.assertEqual(model["cards"]["hashrate"],"Sin medición")
        self.assertEqual(model["cards"]["income"],"Sin medición")

    def test_display_and_channel_provenance(self):
        d=data()
        d["instrumentation"]["display_adapters"]=[{"label":"GPU","source":"os","scope":"desktop"}]
        d["instrumentation"]["cpu_temperature_channels"]=[{"driver":"coretemp","channel":"temp1",
            "label":None,"value_c":42,"source":"linux_hwmon"}]
        m=view(d)
        self.assertEqual(m["rows"][0],("Adaptador","GPU","os","desktop"))
        self.assertEqual(m["rows"][1],("Temperatura CPU","42.00 °C","linux_hwmon","coretemp / temp1"))
        self.assertEqual(m["cards"]["temperature"],"Canales del SO")

    def test_external_mean_never_current_power(self):
        d=data()
        d["external_meter"]={"started_at_utc":"2026-12-06T12:00:00Z","ended_at_utc":"2026-12-06T12:10:00Z",
            "declared_energy_wh":5,"calculated_mean_wall_watts":30,"declared_temperature_c":None,
            "temperature_location":None}
        m=view(d)
        self.assertIn("30.00 W",m["external"])
        self.assertIn("sin calibración",m["external"])
        self.assertEqual(m["cards"]["power"],UNKNOWN)
        self.assertEqual(m["cards"]["temperature"],UNKNOWN)

    def test_numeric_missing_nonfinite_boolean(self):
        for value in (None,True,float("nan"),float("inf"),"0"):
            self.assertEqual(numeric(value,"W"),UNKNOWN)
        self.assertEqual(numeric(0,"W"),"0.00 W")
