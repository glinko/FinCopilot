"""Source traceability and strict artifact negatives; synthetic XML only."""

import copy
import importlib.util
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

path = Path(__file__).resolve().parents[1] / "integration/p125_matrix_support.py"
spec = importlib.util.spec_from_file_location("p125_matrix_support_unit", path)
support = importlib.util.module_from_spec(spec)
spec.loader.exec_module(support)


def matrix():
    return json.loads(support.MATRIX.read_text())


def artifact(tmp_path, *, omit=None, outcome=None):
    tree = ET.Element("testsuite")
    required = set.union(*support.validate(matrix()).values())
    for index, (module, name) in enumerate(sorted(required)):
        if index == omit:
            continue
        case = ET.SubElement(tree, "testcase", classname=module, name=name)
        if index == 0 and outcome:
            ET.SubElement(case, outcome)
    path = tmp_path / "synthetic.xml"
    ET.ElementTree(tree).write(path)
    return path


def test_all_forty_obligations_have_source_matched_exact_selectors(tmp_path):
    required = support.validate(matrix())
    assert len(required) == 40
    assert support.verify_execution(matrix(), [artifact(tmp_path)])["requirements"] == 40


@pytest.mark.parametrize("fault", ["missing", "duplicate", "outcome", "path", "function"])
def test_changed_or_incomplete_source_matrix_is_rejected(fault):
    value = copy.deepcopy(matrix())
    if fault == "missing":
        value["rows"].pop()
    elif fault == "duplicate":
        value["rows"][0] = value["rows"][1]
    elif fault == "outcome":
        value["rows"][0]["expected"] = "Invented weaker requirement"
    elif fault == "path":
        value["rows"][0]["selectors"] = ["../../outside.py::test_x"]
    else:
        value["rows"][0]["selectors"][0] += "_missing"
    with pytest.raises(ValueError):
        support.validate(value)


@pytest.mark.parametrize("outcome", ["failure", "error", "skipped"])
def test_nonpassing_execution_never_establishes_coverage(tmp_path, outcome):
    with pytest.raises(ValueError):
        support.verify_execution(matrix(), [artifact(tmp_path, outcome=outcome)])


def test_missing_case_and_entity_artifacts_are_rejected(tmp_path):
    with pytest.raises(ValueError):
        support.verify_execution(matrix(), [artifact(tmp_path, omit=0)])
    bad = tmp_path / "entity.xml"
    bad.write_text('<!DOCTYPE x [<!ENTITY a "private">]><testsuite/>')
    with pytest.raises(ValueError):
        support.verify_execution(matrix(), [bad])
