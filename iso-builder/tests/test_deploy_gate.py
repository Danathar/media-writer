"""The deploy job is opt-in (#109): it must never run without an explicit flag.

This repository holds no CLOUDFLARE_API_TOKEN, and the checked-in wrangler
configs still name the legacy domains (projectbluefin.io root,
relay.tunaos.org). An unconditional deploy failed every push to main, and once
credentials exist it could publish to domains this project does not own. The
job therefore runs only when the repository variable ISO_BUILDER_DEPLOY_ENABLED
is 'true', on a push to main, and never on workflow_dispatch.
"""
from pathlib import Path
import yaml

WORKFLOW = yaml.safe_load((Path(__file__).parents[2] / '.github/workflows/iso-builder-ci.yml').read_text())
JOB = WORKFLOW['jobs']['deploy']


def test_deploy_requires_the_opt_in_variable():
    assert "vars.ISO_BUILDER_DEPLOY_ENABLED == 'true'" in JOB['if']


def test_deploy_still_requires_main_and_push():
    assert "github.ref == 'refs/heads/main'" in JOB['if']
    assert "github.event_name == 'push'" in JOB['if']


def test_deploy_waits_for_e2e_and_wasm():
    assert JOB['needs'] == ['e2e', 'wasm']


def test_deploy_steps_still_verify_production():
    names = [step.get('name', '') for step in JOB['steps']]
    assert any(name.startswith('deploy app') for name in names)
    assert any(name.startswith('verify production') for name in names)