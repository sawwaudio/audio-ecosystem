/* saww core SDK — generated from daww/next/src by tools/build.mjs (core sha256 d545eba3aac3a3e5bdb4c2e0c472495bf2cc377ea92cacee0e6a6264fcfb3456). Do not edit. */
(() => {
// ---- wav.mjs
// wav.mjs — streaming RIFF/RF64 WAVE reader and writer.
// Single source of truth for WAV I/O. Works on any Blob (browser File, Node fs.openAsBlob).
// Never resamples, never normalises, never dithers unless asked explicitly.

const KSDATA_TAIL = [0x00, 0x00, 0x10, 0x00, 0x80, 0x00, 0x00, 0xaa, 0x00, 0x38, 0x9b, 0x71];

async function readView(blob, offset, length) {
  return new DataView(await blob.slice(offset, offset + length).arrayBuffer());
}
const fourcc = (v, o) => String.fromCharCode(v.getUint8(o), v.getUint8(o + 1), v.getUint8(o + 2), v.getUint8(o + 3));
const u64 = (v, o) => {
  const x = v.getBigUint64(o, true);
  if (x > BigInt(Number.MAX_SAFE_INTEGER)) throw new Error('WAV: 64-bit size exceeds safe range');
  return Number(x);
};

function parseFmt(v, size) {
  if (size < 16) throw new Error('WAV: fmt chunk too short');
  let tag = v.getUint16(0, true);
  const channels = v.getUint16(2, true), rate = v.getUint32(4, true), byteRate = v.getUint32(8, true);
  const align = v.getUint16(12, true), bits = v.getUint16(14, true);
  let channelMask = 0, validBits = bits;
  if (tag === 0xfffe) {
    if (size < 40 || v.getUint16(16, true) < 22) throw new Error('WAV: malformed WAVE_FORMAT_EXTENSIBLE');
    validBits = v.getUint16(18, true) || bits;
    channelMask = v.getUint32(20, true);
    if (KSDATA_TAIL.some((x, i) => v.getUint8(28 + i) !== x)) throw new Error('WAV: unsupported sub-format GUID');
    tag = v.getUint32(24, true);
  }
  let format;
  if (tag === 1 && [8, 16, 24, 32].includes(bits)) format = 'pcm';
  else if (tag === 3 && (bits === 32 || bits === 64)) format = 'float';
  else throw new Error(`WAV: unsupported encoding (tag ${tag}, ${bits}-bit). Supported: PCM 8/16/24/32, float 32/64`);
  if (channels < 1 || channels > 8) throw new Error('WAV: 1–8 channels supported');
  if (!rate || align !== channels * bits / 8 || byteRate !== rate * align) throw new Error('WAV: inconsistent fmt fields');
  return { format, bits, validBits, channels, rate, align, channelMask };
}

/** Parse the header of a WAV/RF64 Blob. Returns layout metadata; never reads the audio payload. */
async function inspectWav(blob) {
  if (blob.size < 12) throw new Error('WAV: header incomplete');
  const h = await readView(blob, 0, 12);
  const container = fourcc(h, 0);
  if (!(container === 'RIFF' || container === 'RF64') || fourcc(h, 8) !== 'WAVE') throw new Error('Not a RIFF/RF64 WAVE file');
  const warnings = [];
  if (container === 'RIFF' && h.getUint32(4, true) + 8 !== blob.size) warnings.push(`RIFF size field (${h.getUint32(4, true) + 8}) ≠ file size (${blob.size})`);
  let p = 12, fmt = null, data = null, ds64 = null;
  const chunks = [];
  while (p + 8 <= blob.size) {
    const c = await readView(blob, p, 8);
    const id = fourcc(c, 0);
    let size = c.getUint32(4, true);
    const body = p + 8;
    if (id === 'ds64') { const v = await readView(blob, body, Math.min(size, 24)); ds64 = { riff: u64(v, 0), data: u64(v, 8) }; }
    if (id === 'data' && container === 'RF64' && size === 0xffffffff) { if (!ds64) throw new Error('RF64: missing ds64'); size = ds64.data; }
    chunks.push({ id, offset: body, size });
    if (id === 'fmt ') { if (fmt) throw new Error('WAV: duplicate fmt chunk'); fmt = parseFmt(await readView(blob, body, Math.min(size, 40)), size); }
    else if (id === 'data') {
      if (data) throw new Error('WAV: multiple data chunks');
      let bytes = size;
      if (body + size > blob.size) { bytes = blob.size - body; warnings.push('data chunk truncated by end of file'); }
      data = { offset: body, bytes };
    }
    const next = body + size + (size & 1);
    if (next <= p) break;
    p = next;
  }
  if (!fmt) throw new Error('WAV: missing fmt chunk');
  if (!data) throw new Error('WAV: missing data chunk');
  if (data.bytes % fmt.align) warnings.push('data length is not a whole number of frames; trailing bytes ignored');
  const frames = Math.floor(data.bytes / fmt.align);
  return { container, ...fmt, offset: data.offset, bytes: frames * fmt.align, frames, duration: frames / fmt.rate, chunks, warnings };
}

/** Decode n interleaved frames from a DataView into planar Float64Arrays (one per channel). */
function decodeInto(view, meta, n, out) {
  const ch = meta.channels, bytes = meta.bits >> 3;
  for (let c = 0; c < ch; c++) {
    const o = out[c];
    let p = c * bytes;
    const stride = meta.align;
    if (meta.format === 'float') {
      if (meta.bits === 32) for (let i = 0; i < n; i++, p += stride) o[i] = view.getFloat32(p, true);
      else for (let i = 0; i < n; i++, p += stride) o[i] = view.getFloat64(p, true);
    } else if (meta.bits === 16) for (let i = 0; i < n; i++, p += stride) o[i] = view.getInt16(p, true) / 32768;
    else if (meta.bits === 24) for (let i = 0; i < n; i++, p += stride) {
      const x = view.getUint8(p) | (view.getUint8(p + 1) << 8) | (view.getInt8(p + 2) << 16);
      o[i] = x / 8388608;
    }
    else if (meta.bits === 32) for (let i = 0; i < n; i++, p += stride) o[i] = view.getInt32(p, true) / 2147483648;
    else for (let i = 0; i < n; i++, p += stride) o[i] = (view.getUint8(p) - 128) / 128;
  }
  return out;
}

/** Async iterator over planar Float64 blocks of a WAV region. Block boundaries never change results downstream. */
async function* readFrames(blob, meta, { start = 0, end = meta.frames, blockFrames = 65536 } = {}) {
  start = Math.max(0, Math.min(start, meta.frames)); end = Math.max(start, Math.min(end, meta.frames));
  for (let f = start; f < end; f += blockFrames) {
    const n = Math.min(blockFrames, end - f);
    const view = await readView(blob, meta.offset + f * meta.align, n * meta.align);
    const out = Array.from({ length: meta.channels }, () => new Float64Array(n));
    yield { start: f, n, channels: decodeInto(view, meta, n, out), view };
  }
}

/** Build a WAV header. Uses RF64 automatically when the payload exceeds RIFF's 4 GiB limit. */
function wavHeader({ format = 'float', bits = 32, channels, rate, frames }) {
  if (!(format === 'float' ? [32, 64] : [16, 24, 32]).includes(bits)) throw new Error('wavHeader: unsupported bit depth');
  const align = channels * bits / 8, bytes = frames * align, pad = bytes & 1;
  const rf64 = bytes + pad + 80 > 0xffffffff;
  const fmtSize = format === 'float' ? 18 : 16;
  const size = 12 + (rf64 ? 36 : 0) + 8 + fmtSize + (format === 'float' ? 12 : 0) + 8;
  const v = new DataView(new ArrayBuffer(size));
  let p = 0;
  const str = s => { for (const ch of s) v.setUint8(p++, ch.charCodeAt(0)); };
  const u32 = x => { v.setUint32(p, x, true); p += 4; };
  const u16 = x => { v.setUint16(p, x, true); p += 2; };
  const u64w = x => { v.setBigUint64(p, BigInt(x), true); p += 8; };
  str(rf64 ? 'RF64' : 'RIFF'); u32(rf64 ? 0xffffffff : size - 8 + bytes + pad); str('WAVE');
  if (rf64) { str('ds64'); u32(28); u64w(size - 8 + bytes + pad); u64w(bytes); u64w(frames); u32(0); }
  str('fmt '); u32(fmtSize); u16(format === 'float' ? 3 : 1); u16(channels); u32(rate); u32(rate * align); u16(align); u16(bits);
  if (format === 'float') { u16(0); str('fact'); u32(4); u32(Math.min(frames, 0xffffffff)); }
  str('data'); u32(rf64 ? 0xffffffff : bytes);
  return v.buffer;
}

/** Deterministic xorshift32 RNG for reproducible dither. */
function rng32(seed = 1) {
  let x = seed >>> 0 || 1;
  return () => { x ^= x << 13; x >>>= 0; x ^= x >>> 17; x ^= x << 5; x >>>= 0; return x / 4294967296; };
}

/**
 * Encode planar float samples to interleaved bytes. Integer output rejects overflow instead of clipping silently.
 * dither: 'none' | 'tpdf' (±1 LSB triangular, seeded and reproducible).
 */
function encodeFrames(planar, { format = 'float', bits = 32, dither = 'none', random = rng32(1) } = {}) {
  const ch = planar.length, n = planar[0].length, bytes = bits >> 3, v = new DataView(new ArrayBuffer(n * ch * bytes));
  const scale = 2 ** (bits - 1), max = scale - 1, min = -scale;
  let p = 0;
  for (let i = 0; i < n; i++) for (let c = 0; c < ch; c++, p += bytes) {
    const x = planar[c][i];
    if (!Number.isFinite(x)) throw new Error('encode: non-finite sample');
    if (format === 'float') { if (bits === 32) v.setFloat32(p, x, true); else v.setFloat64(p, x, true); continue; }
    let q = Math.round(x * scale + (dither === 'tpdf' ? random() - random() : 0));
    if (q > max || q < min) throw new Error(`encode: ${bits}-bit overflow at frame ${i} (no silent clipping)`);
    if (bits === 16) v.setInt16(p, q, true);
    else if (bits === 24) { v.setUint8(p, q & 255); v.setUint8(p + 1, (q >> 8) & 255); v.setInt8(p + 2, q >> 16); }
    else v.setInt32(p, q, true);
  }
  return v.buffer;
}

/** Convenience: planar arrays → complete WAV Blob (in memory). */
function makeWav(planar, rate, opts = {}) {
  const { format = 'float', bits = 32 } = opts;
  const body = encodeFrames(planar, opts);
  const parts = [wavHeader({ format, bits, channels: planar.length, rate, frames: planar[0].length }), body];
  if (body.byteLength & 1) parts.push(new Uint8Array(1));
  return new Blob(parts, { type: 'audio/wav' });
}

// ---- sha256.mjs
// sha256.mjs — incremental SHA-256 (FIPS 180-4). WebCrypto has no streaming digest,
// and multi-GB DJ mixes cannot be loaded whole, so this hashes chunk by chunk.

const K = new Uint32Array([
  0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
  0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
  0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
  0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
  0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
  0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
  0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
  0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2]);

function createSha256() {
  const H = new Uint32Array([0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19]);
  const W = new Uint32Array(64), buf = new Uint8Array(64);
  let used = 0, total = 0;
  function block(b, o) {
    for (let i = 0; i < 16; i++, o += 4) W[i] = (b[o] << 24) | (b[o + 1] << 16) | (b[o + 2] << 8) | b[o + 3];
    for (let i = 16; i < 64; i++) {
      const x = W[i - 15], y = W[i - 2];
      const s0 = ((x >>> 7) | (x << 25)) ^ ((x >>> 18) | (x << 14)) ^ (x >>> 3);
      const s1 = ((y >>> 17) | (y << 15)) ^ ((y >>> 19) | (y << 13)) ^ (y >>> 10);
      W[i] = (W[i - 16] + s0 + W[i - 7] + s1) | 0;
    }
    let a = H[0], b2 = H[1], c = H[2], d = H[3], e = H[4], f = H[5], g = H[6], h = H[7];
    for (let i = 0; i < 64; i++) {
      const S1 = ((e >>> 6) | (e << 26)) ^ ((e >>> 11) | (e << 21)) ^ ((e >>> 25) | (e << 7));
      const t1 = (h + S1 + ((e & f) ^ (~e & g)) + K[i] + W[i]) | 0;
      const S0 = ((a >>> 2) | (a << 30)) ^ ((a >>> 13) | (a << 19)) ^ ((a >>> 22) | (a << 10));
      const t2 = (S0 + ((a & b2) ^ (a & c) ^ (b2 & c))) | 0;
      h = g; g = f; f = e; e = (d + t1) | 0; d = c; c = b2; b2 = a; a = (t1 + t2) | 0;
    }
    H[0] += a; H[1] += b2; H[2] += c; H[3] += d; H[4] += e; H[5] += f; H[6] += g; H[7] += h;
  }
  return {
    update(data) {
      const b = data instanceof Uint8Array ? data : new Uint8Array(data.buffer ?? data, data.byteOffset ?? 0, data.byteLength);
      let i = 0; total += b.length;
      if (used) { while (used < 64 && i < b.length) buf[used++] = b[i++]; if (used === 64) { block(buf, 0); used = 0; } }
      for (; i + 64 <= b.length; i += 64) block(b, i);
      while (i < b.length) buf[used++] = b[i++];
      return this;
    },
    hex() {
      const bits = total * 8;
      buf[used++] = 0x80;
      if (used > 56) { buf.fill(0, used); block(buf, 0); used = 0; }
      buf.fill(0, used, 56);
      const v = new DataView(buf.buffer);
      v.setUint32(56, Math.floor(bits / 4294967296)); v.setUint32(60, bits >>> 0);
      block(buf, 0);
      return Array.from(H, x => x.toString(16).padStart(8, '0')).join('');
    },
  };
}

async function sha256Blob(blob, { chunk = 4 << 20, onProgress } = {}) {
  const h = createSha256();
  for (let p = 0; p < blob.size; p += chunk) {
    h.update(new Uint8Array(await blob.slice(p, p + chunk).arrayBuffer()));
    onProgress?.(Math.min(1, (p + chunk) / blob.size));
  }
  return h.hex();
}

// ---- loudness.mjs
// loudness.mjs — streaming ITU-R BS.1770-4 / EBU R128 meter + signal statistics.
// One pass, any block size, bit-identical results regardless of how the input is chunked
// (every computation is per-sample in time order; block boundaries carry state).
// Validated by test/loudness.test.mjs against EBU Tech 3341/3342 cases and FFmpeg ebur128.

const LOG = x => 10 * Math.log10(x);
const energyToLufs = e => (e > 0 ? -0.691 + LOG(e) : -Infinity);

/** K-weighting biquads for any sample rate (bilinear-derived; equals the BS.1770 48 kHz tables). */
function kWeighting(rate) {
  let K = Math.tan(Math.PI * 1681.974450955533 / rate), Q = 0.7071752369554196;
  const Vh = 10 ** (3.999843853973347 / 20), Vb = Vh ** 0.4996667741545416;
  let a0 = 1 + K / Q + K * K;
  const shelf = [(Vh + Vb * K / Q + K * K) / a0, 2 * (K * K - Vh) / a0, (Vh - Vb * K / Q + K * K) / a0, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0];
  K = Math.tan(Math.PI * 38.13547087602444 / rate); Q = 0.5003270373238773; a0 = 1 + K / Q + K * K;
  const hp = [1, -2, 1, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0];
  return [shelf, hp];
}

/** BS.1770 channel weights. 5.1 assumed in WAV order L R C LFE Ls Rs (LFE excluded). */
function channelWeights(n) {
  if (n === 5) return [1, 1, 1, 1.41, 1.41];
  if (n === 6) return [1, 1, 1, 0, 1.41, 1.41];
  return Array(n).fill(1);
}

/** Polyphase windowed-sinc interpolator for true-peak estimation (BS.1770-4 Annex 2 method, longer kernel). */
function truePeakKernel(rate) {
  const L = rate < 96000 ? 4 : rate < 192000 ? 2 : 1, H = 16, beta = 8;
  const i0 = x => { let s = 1, t = 1; for (let k = 1; k < 50; k++) { t *= (x / (2 * k)) ** 2; s += t; } return s; };
  const phases = [];
  for (let p = 1; p < L; p++) {
    const f = p / L, h = new Float64Array(2 * H);
    let sum = 0;
    for (let k = 0; k < 2 * H; k++) {
      const t = k - (H - 1) - f; // tap k multiplies x[n - (H-1) + k]
      const sinc = t === 0 ? 1 : Math.sin(Math.PI * t) / (Math.PI * t);
      const r = t / (H + 0.5);
      const w = Math.abs(r) >= 1 ? 0 : i0(beta * Math.sqrt(1 - r * r)) / i0(beta);
      h[k] = sinc * w; sum += h[k];
    }
    for (let k = 0; k < 2 * H; k++) h[k] /= sum;
    phases.push(h);
  }
  const l1 = Math.max(1, ...phases.map(h => h.reduce((a, b) => a + Math.abs(b), 0)));
  return { L, H, phases, l1 };
}

function createMeter(rate, channels, { truePeak = true } = {}) {
  if (!(rate >= 8000 && rate <= 768000)) throw new Error('Meter: unsupported sample rate');
  const weights = channelWeights(channels);
  const kw = kWeighting(rate);
  const [s, hp] = kw;
  // filter state per channel: shelf z1,z2 ; hp z1,z2
  const st = Array.from({ length: channels }, () => new Float64Array(4));
  // 100 ms sub-blocks with fractional-rate-safe boundaries
  let sub = 0, subEnd = Math.round(rate / 10), subE = 0, subN = 0, pos = 0;
  const subs = []; // energy sums and counts of last 30 sub-blocks
  const momentary = [], shortTerm = [];
  // stats
  const peak = new Float64Array(channels), sum = new Float64Array(channels), sumSq = new Float64Array(channels);
  const clipRun = new Int32Array(channels); let clipEvents = 0, overs = 0, nonFinite = 0;
  let orBits24 = 0, beyond24 = false;
  // true peak
  const tp = truePeak ? truePeakKernel(rate) : null;
  const H = tp?.H ?? 0, hist = Array.from({ length: channels }, () => new Float64Array(2 * H));
  let tpMax = 0, tpSeen = 0; const tpCh = new Float64Array(channels);

  function closeSub() {
    subs.push([subE, subN]); if (subs.length > 30) subs.shift();
    const blockE = (k) => { let e = 0, n = 0; for (let i = subs.length - k; i < subs.length; i++) { e += subs[i][0]; n += subs[i][1]; } return e / n; };
    if (subs.length >= 4) momentary.push(blockE(4));
    if (subs.length >= 30) shortTerm.push(blockE(30));
    sub++; subE = 0; subN = 0; subEnd = Math.round((sub + 1) * rate / 10);
  }

  function truePeakBlock(c, x, n) {
    // Evaluate interpolated points between ext[j] and ext[j+1] where ext = hist ++ x.
    const hc = hist[c], ext = new Float64Array(2 * H + n);
    ext.set(hc); ext.set(x.subarray(0, n), 2 * H);
    const ph = tp.phases, G = 32;
    // points between ext[m] and ext[m+1] need ext[m-H+1 .. m+H]; valid m in [H-1, H-1+n)
    for (let g0 = H - 1; g0 < H - 1 + n; g0 += G) {
      const g1 = Math.min(g0 + G, H - 1 + n);
      let local = 0;
      for (let k = g0 - H + 1; k < g1 + H; k++) { const a = Math.abs(ext[k]); if (a > local) local = a; }
      if (local * tp.l1 <= tpCh[c]) continue; // rigorous bound: nothing here can raise the maximum
      for (let m = g0; m < g1; m++) {
        const base = m - H + 1;
        for (let p = 0; p < ph.length; p++) {
          const h = ph[p]; let y = 0;
          for (let k = 0; k < 2 * H; k++) y += h[k] * ext[base + k];
          const a = Math.abs(y); if (a > tpCh[c]) tpCh[c] = a;
        }
      }
    }
    hc.set(ext.subarray(n, n + 2 * H));
  }

  return {
    rate, channels,
    /** planar: Float64Array|Float32Array per channel; n frames */
    push(planar, n = planar[0].length) {
      for (let c = 0; c < channels; c++) {
        const x = planar[c];
        let pk = peak[c], sm = sum[c], sq = sumSq[c], run = clipRun[c];
        for (let i = 0; i < n; i++) {
          const v = x[i];
          if (!Number.isFinite(v)) { nonFinite++; continue; }
          const a = v < 0 ? -v : v;
          if (a > pk) pk = a;
          sm += v; sq += v * v;
          if (a > 1) overs++;
          if (a >= 0.99999) { if (++run === 3) clipEvents++; } else run = 0;
          if (!beyond24) { const q = v * 8388608; if (q === Math.round(q)) orBits24 |= q; else beyond24 = true; }
        }
        peak[c] = pk; sum[c] = sm; sumSq[c] = sq; clipRun[c] = run;
        if (tp && tp.L > 1) truePeakBlock(c, x, n);
      }
      // K-weighted energy, sample-sequential so chunking cannot change the result
      for (let i = 0; i < n; i++) {
        let e = 0;
        for (let c = 0; c < channels; c++) {
          const w = weights[c]; if (!w) continue;
          const z = st[c], x = planar[c][i];
          const v = Number.isFinite(x) ? x : 0;
          const y1 = s[0] * v + z[0]; z[0] = s[1] * v - s[3] * y1 + z[1]; z[1] = s[2] * v - s[4] * y1;
          const y2 = y1 + z[2]; z[2] = hp[1] * y1 - hp[3] * y2 + z[3]; z[3] = y1 - hp[4] * y2;
          e += w * y2 * y2;
        }
        subE += e; subN++; pos++;
        if (pos === subEnd) closeSub();
      }
    },
    finish() {
      // flush true-peak interpolator with H zeros so the final samples are fully evaluated
      if (tp && tp.L > 1) for (let c = 0; c < channels; c++) truePeakBlock(c, new Float64Array(H), H);
      tpMax = Math.max(...peak, ...(tp && tp.L > 1 ? tpCh : []));
      tpSeen = pos;
      const gated = (blocks, rel) => {
        const abs = blocks.filter(e => energyToLufs(e) >= -70);
        if (!abs.length) return { gate: -Infinity, kept: [] };
        const gate = energyToLufs(abs.reduce((a, b) => a + b, 0) / abs.length) + rel;
        return { gate, kept: abs.filter(e => energyToLufs(e) >= gate) };
      };
      const I = gated(momentary, -10);
      const integrated = I.kept.length ? energyToLufs(I.kept.reduce((a, b) => a + b, 0) / I.kept.length) : -Infinity;
      const S = gated(shortTerm, -20);
      const st2 = S.kept.map(energyToLufs).sort((a, b) => a - b);
      const pct = p => st2[Math.min(st2.length - 1, Math.max(0, Math.round((st2.length - 1) * p)))];
      const lraLow = st2.length ? pct(0.10) : -Infinity, lraHigh = st2.length ? pct(0.95) : -Infinity;
      const frames = tpSeen;
      const rms = Array.from(sumSq, q => Math.sqrt(q / Math.max(1, frames)));
      const dc = Array.from(sum, q => q / Math.max(1, frames));
      const tz = orBits24 ? 31 - Math.clz32(orBits24 & -orBits24) : 24;
      const rmsAll = Math.sqrt(sumSq.reduce((a, b) => a + b, 0) / Math.max(1, frames * channels));
      return {
        frames, rate, channels,
        integrated, gateRelative: I.gate,
        momentaryMax: momentary.length ? energyToLufs(Math.max(...momentary)) : -Infinity,
        shortTermMax: shortTerm.length ? energyToLufs(Math.max(...shortTerm)) : -Infinity,
        lra: st2.length ? lraHigh - lraLow : 0, lraLow, lraHigh,
        samplePeak: Math.max(...peak), samplePeakDb: 20 * Math.log10(Math.max(...peak)),
        truePeak: tpMax, truePeakDb: 20 * Math.log10(tpMax), truePeakOversample: tp?.L ?? 1,
        rms, rmsDb: 20 * Math.log10(rmsAll), dc,
        crestDb: 20 * Math.log10(Math.max(...peak) / rmsAll),
        overs, clipEvents, nonFinite,
        // smallest grid the content sits on: 24 = uses ≥24-bit resolution or is float beyond it
        effectiveBits: beyond24 ? null : (orBits24 ? 24 - tz : 0),
        beyond24Bit: beyond24,
        shortTermCurve: Float32Array.from(shortTerm, energyToLufs),
      };
    },
  };
}

/** Analyse a whole WAV Blob in one streaming pass. */
async function analyzeWav(blob, meta, { onProgress, blockFrames = 65536, readFrames } = {}) {
  const m = createMeter(meta.rate, meta.channels);
  for await (const b of readFrames(blob, meta, { blockFrames })) { m.push(b.channels, b.n); onProgress?.((b.start + b.n) / meta.frames); }
  return m.finish();
}

// ---- material.mjs
// material.mjs — "saww material" v1: how SAE / SSA hand cut-and-processed real recordings to DAWW.
// One ordinary WAV file. The manifest (JSON) travels inside a private RIFF chunk 'sawm', which every
// other audio program ignores. The manifest pins the audio payload by SHA-256, so DAWW can prove on
// arrival that not a single sample changed in transit, and it carries provenance, rights and the
// exact processing chain (nothing hidden).


const MATERIAL_CHUNK = 'sawm';
const MATERIAL_SCHEMA = 'saww.material/1';
const APPS = ['SAE', 'SSA', 'DAWW', 'USER'];

/** SHA-256 of the audio payload only (data chunk bytes). Tags and manifest edits do not change it. */
async function audioSha256(blob, meta) {
  meta ??= await inspectWav(blob);
  const h = createSha256();
  for (let p = 0; p < meta.bytes; p += 4 << 20) h.update(new Uint8Array((await readView(blob, meta.offset + p, Math.min(4 << 20, meta.bytes - p))).buffer));
  return h.hex();
}

/** Validate and normalise a manifest. Throws with a readable reason. */
function validateManifest(m) {
  const fail = why => { throw new Error('saww material: ' + why); };
  if (!m || typeof m !== 'object') fail('manifest missing');
  if (m.schema !== MATERIAL_SCHEMA) fail(`unknown schema ${m.schema}`);
  if (!m.id || typeof m.id !== 'string') fail('id required');
  if (!m.from || !APPS.includes(m.from.app)) fail('from.app must be one of ' + APPS.join('/'));
  if (!m.audio || !/^[0-9a-f]{64}$/.test(m.audio.sha256 ?? '')) fail('audio.sha256 required');
  for (const k of ['rate', 'channels', 'frames']) if (!Number.isInteger(m.audio[k]) || m.audio[k] <= 0) fail(`audio.${k} required`);
  if (!Array.isArray(m.sources)) fail('sources[] required (may be empty for own recordings)');
  for (const s of m.sources) if (!s.id || !s.license) fail('each source needs id and license');
  if (!Array.isArray(m.processing)) fail('processing[] required (empty = untouched)');
  for (const p of m.processing) if (!p.op) fail('each processing step needs op');
  const music = m.music ?? {};
  if (music.loop && !(Number.isInteger(music.loop.start) && Number.isInteger(music.loop.end) && music.loop.end > music.loop.start)) fail('music.loop must be integer sample frames, end > start');
  if (music.slices && !music.slices.every(Number.isInteger)) fail('music.slices must be integer sample frames');
  return m;
}

/** Rights summary derived from each source's licence — the sender's own claim is not trusted blindly. */
function licenceInfo(license) {
  const L = String(license).toUpperCase().replace(/\s+/g, ' ');
  if (/^(CC0|PD|PUBLIC DOMAIN)/.test(L)) return { commercial: true, attribution: false, shareAlike: false };
  if (L === 'OWNED') return { commercial: true, attribution: false, shareAlike: false };
  if (/^CC BY/.test(L)) return { commercial: !/\bNC\b|-NC/.test(L), attribution: true, shareAlike: /\bSA\b|-SA/.test(L) };
  return { commercial: false, attribution: true, shareAlike: false, unknown: true };
}
function rightsOf(m) {
  const info = m.sources.map(s => ({ s, ...licenceInfo(s.license) }));
  return {
    commercial: info.every(x => x.commercial),
    shareAlike: info.some(x => x.shareAlike),
    unknown: info.filter(x => x.unknown).map(x => x.s.id),
    attribution: info.filter(x => x.attribution).map(({ s }) => [s.title ?? s.id, s.author && `by ${s.author}`, s.license, s.url].filter(Boolean).join(' · ')),
  };
}

function chunkBytes(manifest) {
  const json = new TextEncoder().encode(JSON.stringify(manifest));
  const head = new DataView(new ArrayBuffer(8));
  for (let i = 0; i < 4; i++) head.setUint8(i, MATERIAL_CHUNK.charCodeAt(i));
  head.setUint32(4, json.length, true);
  return json.length & 1 ? [head.buffer, json, new Uint8Array(1)] : [head.buffer, json];
}

/**
 * Wrap an existing WAV (any format the reader supports) as a saww material without touching its samples.
 * Fills audio.* from the file itself and inserts the 'sawm' chunk before 'data'. Any older 'sawm' is replaced.
 */
async function packMaterial(wavBlob, manifest) {
  const meta = await inspectWav(wavBlob);
  const full = { ...manifest, schema: MATERIAL_SCHEMA, audio: { ...(manifest.audio ?? {}), sha256: await audioSha256(wavBlob, meta), rate: meta.rate, channels: meta.channels, frames: meta.frames, format: meta.format, bits: meta.bits } };
  validateManifest(full);
  const dataHeader = meta.offset - 8;
  const parts = [], keep = meta.chunks.filter(c => c.id !== 'data' && c.id !== MATERIAL_CHUNK);
  // rebuild: original header region up to the first chunk, then kept chunks, then sawm, then data
  parts.push(wavBlob.slice(0, 12));
  for (const c of keep) { const end = c.offset + c.size + (c.size & 1); parts.push(wavBlob.slice(c.offset - 8, Math.min(end, wavBlob.size))); }
  parts.push(...chunkBytes(full));
  parts.push(wavBlob.slice(dataHeader, meta.offset + meta.bytes + (meta.bytes & 1)));
  let out = new Blob(parts, { type: 'audio/wav' });
  // patch RIFF / ds64 sizes
  const head = new DataView(await out.slice(0, 12).arrayBuffer());
  if (meta.container === 'RIFF') head.setUint32(4, out.size - 8, true);
  out = new Blob([head.buffer, out.slice(12)], { type: 'audio/wav' });
  if (meta.container === 'RF64') {
    const ds = meta.chunks.find(c => c.id === 'ds64');
    const v = new DataView(await out.slice(ds.offset, ds.offset + 8).arrayBuffer()); v.setBigUint64(0, BigInt(out.size - 8), true);
    out = new Blob([out.slice(0, ds.offset), v.buffer, out.slice(ds.offset + 8)], { type: 'audio/wav' });
  }
  return out;
}

/** Read and verify a material on arrival. Never throws for a plain WAV: it is reported as untagged. */
async function openMaterial(blob) {
  const meta = await inspectWav(blob);
  const c = meta.chunks.find(x => x.id === MATERIAL_CHUNK);
  const sha = await audioSha256(blob, meta);
  if (!c) return { meta, manifest: null, tagged: false, audioSha256: sha, checks: [{ ok: null, what: 'saww 素材タグなし（通常のWAVとして読み込み）' }] };
  let manifest;
  try { manifest = validateManifest(JSON.parse(new TextDecoder().decode(await blob.slice(c.offset, c.offset + c.size).arrayBuffer()))); }
  catch (e) { return { meta, manifest: null, tagged: true, audioSha256: sha, checks: [{ ok: false, what: e.message }] }; }
  const a = manifest.audio, checks = [
    { ok: a.sha256 === sha, what: a.sha256 === sha ? '音声データのSHA-256一致：送り元から1ビットも変わっていません' : '音声データのSHA-256不一致：受け渡しの途中で音が変わっています' },
    { ok: a.rate === meta.rate && a.channels === meta.channels && a.frames === meta.frames, what: `形式 ${meta.rate} Hz · ${meta.channels}ch · ${meta.frames} frames` },
  ];
  const music = manifest.music ?? {};
  if (music.loop) checks.push({ ok: music.loop.end <= meta.frames, what: `ループ ${music.loop.start}–${music.loop.end}` });
  if (music.slices) checks.push({ ok: music.slices.every(s => s >= 0 && s < meta.frames), what: `スライス ${music.slices.length} 点` });
  return { meta, manifest, tagged: true, audioSha256: sha, rights: rightsOf(manifest), checks, verified: checks.every(x => x.ok) };
}

// ---- inbox.mjs
// inbox.mjs — same-origin hand-off between SAE / SSA and DAWW (all served from sawwaudio.github.io).
// Sender: putMaterial(blob, name) stores the WAV in a shared IndexedDB and announces it on a BroadcastChannel.
// DAWW: listMaterials() / onMaterial(cb). Nothing leaves the device. Any app can include this file as-is.
const INBOX_DB = 'saww-materials', INBOX_STORE = 'inbox', INBOX_CHANNEL = 'saww-materials';
function db() {
  return new Promise((res, rej) => { const o = indexedDB.open(INBOX_DB, 1); o.onupgradeneeded = () => o.result.createObjectStore(INBOX_STORE, { keyPath: 'id' }); o.onsuccess = () => res(o.result); o.onerror = () => rej(o.error); });
}
async function tx(mode, fn) {
  const d = await db();
  return new Promise((res, rej) => { const t = d.transaction(INBOX_STORE, mode), r = fn(t.objectStore(INBOX_STORE)); t.oncomplete = () => { d.close(); res(r?.result); }; t.onerror = t.onabort = () => { d.close(); rej(t.error); }; });
}
async function putMaterial(blob, { name = 'material.wav', from = 'USER' } = {}) {
  const id = (crypto.randomUUID?.() ?? Date.now().toString(36) + Math.random().toString(36).slice(2));
  const item = { id, name, from, created: Date.now(), blob };
  await tx('readwrite', s => s.put(item));
  try { const ch = new BroadcastChannel(INBOX_CHANNEL); ch.postMessage({ type: 'material', id, name, from }); ch.close(); } catch { }
  return id;
}
const listMaterials = () => tx('readonly', s => s.getAll()).then(a => a.sort((x, y) => y.created - x.created));
const getMaterial = id => tx('readonly', s => s.get(id));
const deleteMaterial = id => tx('readwrite', s => s.delete(id));
function onMaterial(cb) { const ch = new BroadcastChannel(INBOX_CHANNEL); ch.onmessage = e => e.data?.type === 'material' && cb(e.data); return () => ch.close(); }

// ---- resample.mjs
// resample.mjs — explicit, measured sample-rate conversion. Never called behind the user's back:
// DAWW only converts when an asset's rate differs from the project's, says so, and records it in
// the asset's processing history.
//
// Method: exact rational ratio L/M (e.g. 44100→48000 = 160/147), polyphase windowed sinc.
//   window: Kaiser, β from the stop-band target (Kaiser's formula)
//   passband edge (20000/44100)·min(fin,fout) (= 20 kHz at 44.1 kHz), stop band from 0.5·min(fin,fout)
//   each phase normalised so DC passes exactly; linear phase, no delay (output n sits at input n·M/L)
// Computation in float64. Verified in test/resample.test.mjs (ripple, aliasing, THD+N, DC, timing)
// and cross-checked against FFmpeg's soxr where available.

function gcd(a, b) { while (b) [a, b] = [b, a % b]; return a; }

function besselI0(x) { let s = 1, t = 1; for (let k = 1; k < 64; k++) { t *= (x / (2 * k)) ** 2; s += t; if (t < s * 1e-17) break; } return s; }

/** Filter design for fin→fout. Returns the numbers that are also written into provenance. */
function resampleSpec(fin, fout, { stopbandDb = 150, passband = 20000 / 44100 } = {}) {
  if (!(fin > 0 && fout > 0) || fin % 1 || fout % 1) throw new Error('sample rates must be positive integers');
  const g = gcd(fin, fout), L = fout / g, M = fin / g, lo = Math.min(fin, fout);
  const fp = passband * lo, fs = 0.5 * lo, fc = (fp + fs) / 2;          // Hz
  const dw = 2 * Math.PI * (fs - fp) / fin;                              // transition, rad/input sample
  const A = stopbandDb, beta = A > 50 ? 0.1102 * (A - 8.7) : A >= 21 ? 0.5842 * (A - 21) ** 0.4 + 0.07886 * (A - 21) : 0;
  const half = Math.ceil((A - 7.95) / (2.285 * dw) / 2) + 1;            // taps each side, in input samples
  return { fin, fout, L, M, fc, fp, fs, beta, half, stopbandDb: A, method: 'kaiser-windowed-sinc/polyphase' };
}

function phaseTable(sp) {
  const { L, fin, fc, beta, half } = sp, w = 2 * half, tab = new Float64Array(L * w), k = 2 * fc / fin, i0b = besselI0(beta);
  for (let p = 0; p < L; p++) {
    const frac = p / L; let sum = 0;
    for (let j = 0; j < w; j++) {
      const x = (j - half + 1) - frac;                                    // tap offset from the output position
      const r = x / half, win = Math.abs(r) >= 1 ? 0 : besselI0(beta * Math.sqrt(1 - r * r)) / i0b;
      const v = (x === 0 ? k : Math.sin(Math.PI * k * x) / (Math.PI * x)) * win;
      tab[p * w + j] = v; sum += v;
    }
    for (let j = 0; j < w; j++) tab[p * w + j] /= sum;                   // DC gain exactly 1 for every phase
  }
  return tab;
}

/**
 * Convert planar channels (Float32Array/Float64Array[]) from fin to fout.
 * Output frames = ceil(frames·L/M). Edges are treated as silence. Yields to the event loop
 * every `chunk` output frames when `yieldFn` is given (keeps the UI alive for long files).
 */
async function resamplePlanar(channels, fin, fout, { yieldFn = null, chunk = 1 << 16, ...opt } = {}) {
  const sp = resampleSpec(fin, fout, opt);
  if (fin === fout) return { channels: channels.map(c => Float64Array.from(c)), frames: channels[0]?.length ?? 0, spec: sp };
  const { L, M, half } = sp, w = 2 * half, tab = L * w <= 1 << 23 ? phaseTable(sp) : null;
  if (!tab) throw new Error(`ratio ${fin}:${fout} needs ${L} phases: not supported`);
  const n = channels[0].length, outN = Math.ceil(n * L / M), out = channels.map(() => new Float64Array(outN));
  for (let o = 0; o < outN; o++) {
    const num = o * M, i = Math.floor(num / L), p = num - i * L, base = p * w, j0 = i - half + 1;
    const lo = Math.max(0, -j0), hi = Math.min(w, n - j0);
    for (let c = 0; c < channels.length; c++) {
      const x = channels[c], y = out[c]; let s = 0;
      for (let j = lo; j < hi; j++) s += x[j0 + j] * tab[base + j];
      y[o] = s;
    }
    if (yieldFn && o % chunk === chunk - 1) await yieldFn(o / outN);
  }
  return { channels: out, frames: outN, spec: sp };
}

/** The provenance record DAWW stores in the asset's processing history. */
function resampleRecord(sp, sourceSha256) {
  return { op: 'resample', from: sp.fin, to: sp.fout, ratio: `${sp.L}/${sp.M}`, method: sp.method,
    passbandHz: Math.round(sp.fp), stopbandHz: Math.round(sp.fs), stopbandDb: sp.stopbandDb, taps: 2 * sp.half, sourceSha256 };
}

window.sawwCore = { version: 1, inspectWav, readFrames, makeWav, audioSha256, openMaterial, packMaterial, rightsOf, licenceInfo, putMaterial, listMaterials, getMaterial, deleteMaterial, onMaterial, createMeter, resamplePlanar, resampleSpec, resampleRecord };
})();
