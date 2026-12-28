"""Lexical guard regressions; charts are synthetic, not SRE acceptance evidence."""

import io
import tarfile
import unittest
from unittest.mock import patch

from container_platform.sre_verify import helm_render, inspect_templates, template_tokens
from test_handoff import HELM, descriptor, failure


def inputs_for(raw, vendored):
    chart = b"apiVersion: v2\nname: lexical-fixture\nversion: 0.1.0\n"
    if not vendored:
        return {"Chart.yaml": chart, "templates/probe.yaml": raw}
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w:gz") as archive:
        for name, value in (("Chart.yaml", chart), ("templates/probe.yaml", raw)):
            member = tarfile.TarInfo("lexical-fixture/" + name)
            member.size = len(value)
            archive.addfile(member, io.BytesIO(value))
    return {"Chart.yaml": b"apiVersion: v2\nname: lexical-root\nversion: 0.1.0\n",
            "charts/lexical-fixture-0.1.0.tgz": output.getvalue()}


class LexicalTests(unittest.TestCase):
    def test_delimiter_bypasses_rejected_before_any_helm_execution(self):
        cases = (
            b'{{ printf "%s%s" "}}" (randAlphaNum 32) }}',
            b'{{ printf "%s%s" `}}` (randAlphaNum 32) }}',
            rb'{{ printf "%s%s" "\"}}" (randAlphaNum 32) }}',
            b'{{- printf "%s%s" "}}" (randAlphaNum 32) -}}',
            b'{{/* }} {{ " ` randInt */}}{{ randInt 0 100 }}',
            b'{{- /* }} {{ " ` tpl */ -}}{{- randInt 0 100 -}}',
            b'{{ printf "%s" "}}" }}{{ randInt 0 100 }}',
        )
        d = descriptor()
        for raw in cases:
            for vendored in (False, True):
                with self.subTest(raw=raw, vendored=vendored):
                    with patch("container_platform.sre_verify.subprocess.run", side_effect=AssertionError("Helm must not execute")) as run:
                        failure(self, "sre_template_unsupported", helm_render,
                                inputs_for(raw, vendored), [b"{}"], {}, d["renderer"], d["sre"], "unused-helm")
                        run.assert_not_called()

    def test_unfinished_and_unsupported_lexical_structures_fail_closed(self):
        cases = (b'{{', b'{{ printf "unterminated }}', b'{{ printf `unterminated }}',
                 b'{{/* unterminated }}', b'{{- /* comment */ -}', b'{{/* comment */ now }}',
                 b'{{ printf "value"', b'{{ printf "bad\\q" }}', b'{{ printf "bad\\x0" }}',
                 b'{{ printf "bad\\uD800" }}', b'{{ printf "bad\\U00110000" }}',
                 b'{{ printf "bad\\400" }}', b'{{ printf "newline\n" }}',
                 b'{{ printf "trailing\\', b'{{ printf ("unclosed" }}', b'{{ ) }}',
                 b"{{ 'x' }}", b'{{ printf /* inline */ "value" }}', b'{{ }}',
                 '{{ café }}'.encode(), b'{{ printf "\xff" }}', b'{{ @ }}')
        for raw in cases:
            for vendored in (False, True):
                with self.subTest(raw=raw, vendored=vendored):
                    failure(self, "sre_template_lexical_invalid", inspect_templates, inputs_for(raw, vendored))

    def test_only_unquoted_identifier_tokens_are_checked(self):
        raw = rb'''{{- /* }} {{ " ` randInt tpl */ -}}
{{ printf "%s" "\"}}\\randInt" | quote }}
{{ printf "%s" `}} {{ randAlphaNum` | quote }}'''
        self.assertEqual(list(template_tokens(raw, "synthetic")), [["printf", "quote"], ["printf", "quote"]])
        for vendored in (False, True):
            inspect_templates(inputs_for(raw, vendored))
        self.assertEqual(list(template_tokens(b'{{-3}}', "synthetic")), [[]])


@unittest.skipUnless(HELM, "Explicit local Helm prerequisite unavailable; no download attempted")
class LexicalHelmTests(unittest.TestCase):
    def test_deterministic_quoted_raw_escaped_comments_and_trim_render(self):
        cases = (
            (b'', b'{{ printf "%s" "}}" | quote }}', '}}'),
            (b'', b'{{ printf "%s" `}} {{ randInt` | quote }}', '}} {{ randInt'),
            (b'', rb'{{ printf "%s" "\"}}\\randInt" | quote }}', '"}}\\randInt'),
            (b'', rb'{{ printf "%s" "\x7d\u007d\U0000007d\175" | quote }}', '}}}}'),
            (b'{{/* }} {{ " ` randInt tpl */}}\n', b'{{ "now" | quote }}', 'now'),
            (b'{{- /* }} {{ " ` randInt tpl */ -}}\n{{- $value := "}}" -}}\n', b'{{ $value | quote }}', '}}'),
        )
        d = descriptor()
        for prefix, expression, expected in cases:
            raw = prefix + b'apiVersion: v1\nkind: ConfigMap\nmetadata:\n  name: lexical-probe\ndata:\n  value: ' + expression + b'\n'
            for vendored in (False, True):
                with self.subTest(expression=expression, vendored=vendored):
                    effective, resources, provenance = helm_render(inputs_for(raw, vendored), [b"{}"], {}, d["renderer"], d["sre"], HELM)
                    self.assertEqual(resources[0]["data"]["value"], expected)
                    self.assertTrue(provenance["inspection"]["applicationChartUnmodified"])
                    self.assertEqual(bool(provenance["vendoredMembers"]), vendored)


if __name__ == "__main__":
    unittest.main()
