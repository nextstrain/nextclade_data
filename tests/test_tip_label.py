import unittest
from typing import Any

from scripts.lib.reporting_model import Severity
from scripts.lib.tip_label import tip_label_findings


def make_tree(tip_label: str | None, tips: list[dict[str, Any]]) -> dict[str, Any]:
  display_defaults = {} if tip_label is None else {"tip_label": tip_label}
  return {
    "meta": {"display_defaults": display_defaults},
    "tree": {"name": "root", "node_attrs": {"div": 0}, "children": tips},
  }


def tip(name: str, **attrs: Any) -> dict[str, Any]:
  return {"name": name, "node_attrs": {key: {"value": value} for key, value in attrs.items()}}


def summarize(tree: dict[str, Any]) -> list[tuple[Severity, str, str]]:
  return [(f.severity, f.code, f.problem) for f in tip_label_findings(tree, "test/dataset", "test/dataset/tree.json")]


class TestTipLabel(unittest.TestCase):
  def test_reports_nothing_when_every_tip_has_a_label(self) -> None:
    tree = make_tree("strain", [tip("A", strain="USA/1/2020"), tip("B", strain="USA/2/2020")])
    self.assertEqual(summarize(tree), [])

  def test_warns_when_no_node_has_the_tip_label_attribute(self) -> None:
    tree = make_tree("strain", [tip("MK989714", accession="MK989714"), tip("LT617110", accession="LT617110")])
    self.assertEqual(
      summarize(tree),
      [
        (
          Severity.WARNING,
          "dataset.tip_label.missing_attr",
          "The default tip label is `strain`, but no node of the tree has this attribute",
        )
      ],
    )

  def test_lists_tips_without_label_with_auspice_rules_for_empty_values(self) -> None:
    tree = make_tree(
      "strain_display",
      [tip("A", strain_display="USA/A/2020"), tip("B"), tip("C", strain_display="?"), tip("D", strain_display=2020)],
    )
    self.assertEqual(
      summarize(tree),
      [
        (
          Severity.NOTICE,
          "dataset.tip_label.tips_without_label",
          "Tips without `strain_display` show no tip label in the default view: B, C (2 of 4 tips)",
        )
      ],
    )

  def test_bounds_the_list_of_tips_without_label(self) -> None:
    tips = [tip("A", strain="USA/A/2020")] + [tip(f"T{i:02}") for i in range(12)]
    findings = tip_label_findings(make_tree("strain", tips), "test/dataset", "test/dataset/tree.json")
    self.assertEqual(
      [(f.problem, f.details) for f in findings],
      [
        (
          "Tips without `strain` show no tip label in the default view: "
          "T00, T01, T02, T03, T04, T05, T06, T07, T08, T09 and 2 more (12 of 13 tips)",
          {
            "key": "strain",
            "tips_total": 13,
            "tips_without_label": 12,
            "examples": ["T00", "T01", "T02", "T03", "T04", "T05", "T06", "T07", "T08", "T09"],
          },
        )
      ],
    )

  def test_ignores_absent_and_hidden_tip_labels(self) -> None:
    tips = [tip("A"), tip("B")]
    self.assertEqual(summarize(make_tree(None, tips)) + summarize(make_tree("none", tips)), [])


if __name__ == "__main__":
  unittest.main()
