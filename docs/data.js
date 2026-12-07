const dataPrefix = "⏏†";
const utf8 = new TextDecoder("utf-8", {fatal: true, ignoreBOM: true});

function randomSeed() {
  const pair = new Uint8Array(2);
  // Reject excess values rather than favoring low remainders with a modulo operation.
  do {
    crypto.getRandomValues(pair);
  } while (pair[0] >= alphabet.length);
  const alternate = pair[0] + alphabet.length;
  return alternate < 256 && (pair[1] & 1) ? alternate : pair[0];
}

function shiftLastDigit(value, counter) {
  const last = value % base;
  return value - last + (last + BigInt(counter) % base + base) % base;
}

function encodeData(text) {
  const bytes = new TextEncoder().encode(text);
  if (bytes.length > 0xffffffff) throw Error("Input exceeds the four-byte data length.");
  const seed = randomSeed();
  const header = (1n << 40n) + (BigInt(seed) << 32n) + BigInt(bytes.length);
  const parts = [dataPrefix, encodeInteger(header, 7)];
  for (let offset = 0; offset < bytes.length; offset += 6) {
    let value = 0n;
    for (let i = 0; i < 6; i++) value = value * 256n + BigInt(bytes[offset + i] ?? 0);
    parts.push(encodeInteger(shiftLastDigit(value, seed + offset / 6 + 1), 7));
  }
  return parts.join("");
}

function dataBlock(token, offset, counter) {
  const glyphs = token.slice(offset, offset + 7);
  if (glyphs.length !== 7) throw Error("Truncated data token.");
  const value = shiftLastDigit(decodeInteger(glyphs), -counter);
  if (value >= 1n << 48n) throw Error("Data block exceeds six bytes.");
  return value;
}

function decodeData(token) {
  if (!token.startsWith(dataPrefix)) {
    throw Error(`Invalid data prefix: expected ${dataPrefix}. The token may be damaged or use another protocol.`);
  }
  const header = dataBlock(token, 2, 0);
  if (header >> 40n !== 1n) throw Error("Unsupported data protocol.");
  const seed = Number((header >> 32n) & 255n);
  const length = Number(header & 0xffffffffn);
  // Verify the frame is present before allocating based on an untrusted header.
  if (token.length < 9 + Math.ceil(length / 6) * 7) throw Error("Truncated data token.");
  const bytes = new Uint8Array(length);
  for (let offset = 0; offset < length; offset += 6) {
    const block = offset / 6;
    let value = dataBlock(token, 9 + block * 7, seed + block + 1);
    for (let i = 5; i >= 0; i--) {
      const byte = Number(value & 255n);
      if (offset + i < length) bytes[offset + i] = byte;
      else if (byte !== 0) throw Error("Nonzero data padding.");
      value >>= 8n;
    }
  }
  return bytes;
}

function binaryPreview(bytes) {
  const parts = [];
  for (let i = 0; i < bytes.length;) {
    const first = bytes[i];
    if (first < 128) {
      parts.push(first >= 32 && first < 127 ? String.fromCharCode(first) : "·");
      i++;
      continue;
    }
    // On failure consume just one byte, so even a truncated sequence gets one dot per byte.
    const width = first < 224 ? 2 : first < 240 ? 3 : 4;
    try {
      const char = utf8.decode(bytes.subarray(i, i + width));
      parts.push(/[\p{C}\p{Z}]/u.test(char) ? "·" : char);
      i += width;
    } catch {
      parts.push("·");
      i++;
    }
  }
  return parts.join("");
}

function displayData(bytes) {
  try {
    const text = utf8.decode(bytes);
    if (!/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]/u.test(text)) return text;
  } catch {
    // Binary payloads may still contain readable UTF-8 runs.
  }
  return binaryPreview(bytes);
}

const dataInput = element("data-input");
const dataOutput = element("data-output");
const dataCopy = element("data-copy");
const dataStatus = element("data-status");

function convertData(mode) {
  const input = dataInput.value;
  dataStatus.textContent = "";
  try {
    dataOutput.value = mode === "decode" ? displayData(decodeData(input)) : encodeData(input);
    dataCopy.disabled = false;
  } catch (error) {
    dataOutput.value = "";
    dataStatus.textContent = error.message;
    dataCopy.disabled = true;
  }
}

dataInput.addEventListener("input", () => {
  convertData(dataInput.value.startsWith(dataPrefix) ? "decode" : "encode");
});
element("data-encode").addEventListener("click", () => convertData("encode"));
element("data-decode").addEventListener("click", () => convertData("decode"));
dataCopy.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(dataOutput.value);
    dataStatus.textContent = "Copied.";
  } catch {
    const range = document.createRange();
    range.selectNodeContents(dataOutput);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    dataStatus.textContent = "Output selected. Use your browser’s Copy command.";
  }
});
