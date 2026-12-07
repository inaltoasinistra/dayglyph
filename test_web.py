import json
import shutil
import subprocess
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path


class BrowserResult(HTMLParser):
    result: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "body":
            self.result = dict(attrs).get("data-result")


@unittest.skipUnless(shutil.which("chromium"), "requires headless Chromium")
class TestWebConverter(unittest.TestCase):
    def test_converter(self) -> None:
        root = Path(__file__).resolve().parent
        cli = str(root / "dayglyph")
        binary = subprocess.check_output([cli, "encode"], input=b"A\0\xff\xc3\xa9\xe2\x82B").decode().strip()
        repeated = "x" * (6 * 155)
        repeated_token = subprocess.check_output([cli, "encode"], input=repeated.encode()).decode().strip()
        script = """
        (async () => {
          const input = document.getElementById("data-input");
          const output = document.getElementById("data-output");
          const encode = document.getElementById("data-encode");
          const decode = document.getElementById("data-decode");
          const copy = document.getElementById("data-copy");
          function enter(text) {
            input.value = text;
            input.dispatchEvent(new Event("input"));
            return output.value;
          }
          const result = {};
          let seed = 0;
          crypto.getRandomValues = bytes => { bytes.fill(0); bytes[0] = ++seed; return bytes; };
          result.token = enter("  café 🙂\\nline two  ");
          refreshTimestamp();
          result.afterClock = output.value;
          Object.defineProperty(navigator, "clipboard", {value: {
            writeText: async text => { result.copied = text; }
          }});
          copy.click();
          result.tokenCopied = result.copied;
          encode.click();
          result.regenerated = output.value;
          result.hello = enter("⏏†ψ♫♮↑v⊗◇¤_♥x§◇⊕\\n");
          decode.click();
          result.decodedAgain = output.value;
          result.wrapped = enter(REPEATED_TOKEN);
          const empty = enter("");
          result.emptyTokenLength = empty.length;
          result.emptyText = enter(empty);
          result.preview = enter(BINARY_TOKEN);
          copy.click();
          result.previewCopied = result.copied;
          result.errorOutput = enter(BINARY_TOKEN.slice(0, -1));
          result.error = document.getElementById("data-status").textContent;
          result.copyDisabled = copy.disabled;
          const sample = "⏏" + "⏏†♞·†y∮⌥⬡δ◇%Ξ○⊕↑♮♝ω♛≥π≈".repeat(3);
          result.badPrefixOutput = enter(sample);
          decode.click();
          result.badPrefixError = document.getElementById("data-status").textContent;
          result.badPrefixCopyDisabled = copy.disabled;
          result.words = ["asd", "hello", "abracadabra", "♠∞"].map(enter);
          result.shortFrame = enter("⏏†asd");
          result.shortFrameError = document.getElementById("data-status").textContent;
          encode.click();
          copy.click();
          result.literal = result.copied;
          result.afterOverride = enter(BINARY_TOKEN);
          enter("⏏†");
          encode.click();
          result.literalPrefix = output.value;
          document.body.dataset.result = JSON.stringify(result);
        })().catch(error => document.body.dataset.result = JSON.stringify({error: String(error)}));
        """
        with tempfile.TemporaryDirectory() as directory:
            page = Path(directory) / "index.html"
            html = (root / "docs/index.html").read_text()
            base_url = (root / "docs").as_uri() + "/"
            html = html.replace("<meta charset", f'<base href="{base_url}"><meta charset', 1)
            script = script.replace("BINARY_TOKEN", json.dumps(binary))
            script = script.replace("REPEATED_TOKEN", json.dumps(repeated_token))
            page.write_text(html.replace("</html>", f"<script>{script}</script></html>"))
            rendered = subprocess.check_output([
                "chromium", "--headless", "--no-sandbox", "--disable-gpu", "--allow-file-access-from-files",
                f"--user-data-dir={directory}/profile", "--dump-dom", page.as_uri(),
            ], stderr=subprocess.DEVNULL, text=True, timeout=30)
        parser = BrowserResult()
        parser.feed(rendered)
        self.assertIsNotNone(parser.result)
        result = json.loads(parser.result or "{}")
        self.assertIn("token", result, result)
        for token in (result["token"], result["regenerated"]):
            self.assertEqual(subprocess.check_output([cli, "decode", token]).decode(), "  café 🙂\nline two  ")
        self.assertNotEqual(result["token"], result["regenerated"])
        self.assertEqual(result["tokenCopied"], result["token"])
        self.assertEqual(result["afterClock"], result["token"])
        self.assertEqual(result["hello"], "hello")
        self.assertEqual(result["decodedAgain"], "hello")
        self.assertEqual(result["wrapped"], repeated)
        self.assertEqual(result["emptyTokenLength"], 9)
        self.assertEqual(result["emptyText"], "")
        self.assertEqual(result["preview"], "A··é··B")
        self.assertEqual(result["previewCopied"], result["preview"])
        self.assertEqual(result["errorOutput"], "")
        self.assertTrue(result["error"])
        self.assertTrue(result["copyDisabled"])
        self.assertTrue(result["badPrefixOutput"].startswith("⏏†"))
        self.assertIn("prefix", result["badPrefixError"])
        self.assertTrue(result["badPrefixCopyDisabled"])
        for text, token in zip(("asd", "hello", "abracadabra", "♠∞"), result["words"]):
            self.assertTrue(token.startswith("⏏†"), text)
            self.assertEqual(subprocess.check_output([cli, "decode", token]).decode(), text)
        self.assertEqual(result["shortFrame"], "")
        self.assertIn("Truncated", result["shortFrameError"])
        self.assertEqual(subprocess.check_output([cli, "decode", result["literal"]]).decode(), "⏏†asd")
        self.assertEqual(subprocess.check_output([cli, "decode", result["literalPrefix"]]).decode(), "⏏†")
        self.assertEqual(result["afterOverride"], result["preview"])
