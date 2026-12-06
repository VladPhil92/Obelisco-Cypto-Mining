"""Read-only personal evaluation preflight; no miner launch or authorization."""
import argparse
import json
import sys

from obelisco import __version__
from obelisco.backends import select_backend
from obelisco.engine import load_config, checked_binary, miner_config
from obelisco.hardware import scan
from obelisco.instrumentation import snapshot
from obelisco.safety import check, limits
from obelisco.session import session_status
from obelisco.telemetry import sensor_from_config


def inspect(config_path=None):
    hardware=scan()
    instrumentation=snapshot()
    marker=session_status()
    checks={k:"not_checked" for k in ("config","backend","binary_digest","thermal_sample","pool_format")}
    readings=None
    threads=hardware["suggested_initial_threads"]
    config=None
    if config_path is not None:
        try:
            config=load_config(config_path)
            checks["config"]="pass"
        except (OSError, ValueError, TypeError):
            checks["config"]="blocked"
    if config is not None:
        try:
            select_backend(config)
            miner_config(config,threads,False)
            checks["backend"]="pass"
        except (OSError, ValueError, TypeError):
            checks["backend"]="blocked"
        if checks["backend"]=="pass":
            try:
                checked_binary(config)
                checks["binary_digest"]="pass"
            except (OSError, ValueError, TypeError):
                checks["binary_digest"]="blocked"
            try:
                limit,_,power_limit=limits(config)
                sample=sensor_from_config(config).read()
                check(sample,limit,power_limit)
                readings={"temperature_c":sample.temperature_c,"wall_watts":sample.wall_watts,
                          "source":"configured_sensor_reported_not_calibrated"}
                checks["thermal_sample"]="pass"
            except (OSError, ValueError, TypeError):
                checks["thermal_sample"]="blocked"
            try:
                miner_config(config,threads,True)
                checks["pool_format"]="pass"
            except (OSError, ValueError, TypeError):
                checks["pool_format"]="blocked"
    checks["session_marker"]="blocked" if marker["marker_present"] else "not_present"
    return {"schema":1,"version":__version__,"scope":"personal_read_only_preflight",
            "python_version":".".join(map(str,sys.version_info[:3])),
            "hardware":{k:hardware[k] for k in ("os","architecture","cpu","logical_cpus","ram_gib")},
            "display_adapters":instrumentation["display_adapters"],
            "os_temperature_status":instrumentation["temperature_status"],
            "configured_sensor_sample":readings,"checks":checks,
            "external_engine_launched":False,"mining_performed":False,
            "physical_hardware_validated":False,"independent_review_completed":False,
            "operational_authorization":False,
            "limitations":"Diagnostic only. A matching binary hash is not publisher authentication. A single sensor sample is not validation of accuracy or continuity. Pool format is not wallet ownership, checksum, TLS or connectivity verification. No marker does not prove that no miner process is running."}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",help="Optional existing local configuration; never printed")
    args=parser.parse_args(argv)
    print(json.dumps(inspect(args.config),ensure_ascii=True,allow_nan=False,indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
