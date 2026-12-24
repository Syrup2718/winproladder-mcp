"""PDW generation must validate emitted behavior and stop before writing on failures."""

import pytest
from test_pdw import synthetic_template

from winproladder_mcp import service as service_module
from winproladder_mcp.acceptance import AcceptanceCase
from winproladder_mcp.io_contract import IOContract
from winproladder_mcp.ir import Coil, Ladder, Network, compile_network
from winproladder_mcp.service import Service


@pytest.mark.parametrize("failure", ["source_acceptance", "emitted_acceptance", "emitted_decode"])
def test_pdw_rejects_source_and_emitted_failures_before_writing(tmp_path, monkeypatch, failure):
    template = tmp_path / "template.pdw"
    original = synthetic_template()
    template.write_bytes(original)
    source = Ladder(
        profile="FBs-60MC-test16", networks=[Network(condition="X0", coils=[Coil(address=0)])]
    )
    case = AcceptanceCase(
        name="X0 directly controls Y0",
        scans=[{"inputs": {"X0": True}, "expected": {"Y0": failure != "source_acceptance"}}],
    )
    if failure == "emitted_acceptance":
        build = service_module.build_pdw_project
        altered = compile_network(Network(condition="NOT X0", coils=[Coil(address=0)]))

        def compile_different_behavior(template, payloads, *args, **kwargs):
            assert len(payloads) == 1 and len(payloads[0]) == len(altered)
            return build(template, [altered], *args, **kwargs)

        monkeypatch.setattr(service_module, "build_pdw_project", compile_different_behavior)
    elif failure == "emitted_decode":
        monkeypatch.setattr(service_module, "decode_network", lambda _raw: None)
    message = {
        "source_acceptance": "source acceptance failed",
        "emitted_acceptance": "emitted acceptance failed",
        "emitted_decode": "emitted instruction decode failed",
    }[failure]
    service = Service(tmp_path)
    with pytest.raises(ValueError, match=message):
        service.generate_project_pdw(
            "blocked.pdw",
            template.name,
            source,
            IOContract(inputs=["X0"], outputs=["Y0"]),
            [case],
        )
    assert template.read_bytes() == original
    assert not service.output.exists()
