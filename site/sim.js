/* Small state-vector simulator for the QPC website demo.
 * Same conventions as the Python package: qubit 0 is the leftmost bit of a bitstring. */
(function (root) {
  "use strict";

  var MAX_QUBITS = 12;
  var MAX_OPS = 500;
  var MAX_SOURCE = 4000;
  var ARITY = { x: 1, y: 1, z: 1, h: 1, s: 1, t: 1, cx: 2, cz: 2, swap: 2 };
  var R = Math.SQRT1_2;

  // Single-qubit matrices as [m00re, m00im, m01re, m01im, m10re, m10im, m11re, m11im].
  var MATS = {
    x: [0, 0, 1, 0, 1, 0, 0, 0],
    y: [0, 0, 0, -1, 0, 1, 0, 0],
    z: [1, 0, 0, 0, 0, 0, -1, 0],
    h: [R, 0, R, 0, R, 0, -R, 0],
    s: [1, 0, 0, 0, 0, 0, 0, 1],
    t: [1, 0, 0, 0, 0, 0, R, R],
  };

  function parse(source, nQubits) {
    if (typeof source !== "string" || source.length > MAX_SOURCE) {
      throw new Error("Circuit text is too long.");
    }
    if (!Number.isInteger(nQubits) || nQubits < 1 || nQubits > MAX_QUBITS) {
      throw new Error("Choose between 1 and " + MAX_QUBITS + " qubits.");
    }
    var ops = [];
    var statements = source.split(/[;\n]/);
    for (var i = 0; i < statements.length; i++) {
      var text = statements[i].replace(/#.*$/, "").trim().toLowerCase();
      if (!text) continue;
      var parts = text.split(/\s+/);
      var gate = parts[0];
      if (!Object.prototype.hasOwnProperty.call(ARITY, gate)) {
        throw new Error('Unknown gate "' + gate.slice(0, 12) + '". Use x y z h s t cx cz swap.');
      }
      if (parts.length - 1 !== ARITY[gate]) {
        throw new Error("Gate " + gate + " needs " + ARITY[gate] + " qubit number(s).");
      }
      var qubits = [];
      for (var j = 1; j < parts.length; j++) {
        if (!/^\d{1,2}$/.test(parts[j])) throw new Error("Qubit numbers must be whole numbers.");
        var q = parseInt(parts[j], 10);
        if (q >= nQubits) throw new Error("Qubit " + q + " is out of range for " + nQubits + " qubits.");
        if (qubits.indexOf(q) !== -1) throw new Error("A gate needs different qubits.");
        qubits.push(q);
      }
      if (ops.length >= MAX_OPS) throw new Error("At most " + MAX_OPS + " gates are allowed.");
      ops.push({ gate: gate, qubits: qubits });
    }
    return ops;
  }

  function simulate(ops, n) {
    var size = 1 << n;
    var re = new Float64Array(size);
    var im = new Float64Array(size);
    re[0] = 1;
    for (var k = 0; k < ops.length; k++) {
      var op = ops[k];
      var g = op.gate;
      var a = op.qubits[0];
      var b = op.qubits[1];
      var bitA = 1 << (n - 1 - a);
      var bitB = b === undefined ? 0 : 1 << (n - 1 - b);
      var i, j, ar, ai, br, bi, t;
      if (MATS[g]) {
        var m = MATS[g];
        for (i = 0; i < size; i++) {
          if (i & bitA) continue;
          j = i | bitA;
          ar = re[i]; ai = im[i]; br = re[j]; bi = im[j];
          re[i] = m[0] * ar - m[1] * ai + m[2] * br - m[3] * bi;
          im[i] = m[0] * ai + m[1] * ar + m[2] * bi + m[3] * br;
          re[j] = m[4] * ar - m[5] * ai + m[6] * br - m[7] * bi;
          im[j] = m[4] * ai + m[5] * ar + m[6] * bi + m[7] * br;
        }
      } else if (g === "cx") {
        for (i = 0; i < size; i++) {
          if (!(i & bitA) || (i & bitB)) continue;
          j = i | bitB;
          t = re[i]; re[i] = re[j]; re[j] = t;
          t = im[i]; im[i] = im[j]; im[j] = t;
        }
      } else if (g === "cz") {
        for (i = 0; i < size; i++) {
          if ((i & bitA) && (i & bitB)) { re[i] = -re[i]; im[i] = -im[i]; }
        }
      } else if (g === "swap") {
        for (i = 0; i < size; i++) {
          if ((i & bitA) && !(i & bitB)) {
            j = (i & ~bitA) | bitB;
            t = re[i]; re[i] = re[j]; re[j] = t;
            t = im[i]; im[i] = im[j]; im[j] = t;
          }
        }
      }
    }
    return { re: re, im: im, n: n };
  }

  function probabilities(state) {
    var p = new Float64Array(state.re.length);
    var total = 0;
    for (var i = 0; i < p.length; i++) {
      p[i] = state.re[i] * state.re[i] + state.im[i] * state.im[i];
      total += p[i];
    }
    for (i = 0; i < p.length; i++) p[i] /= total;
    return p;
  }

  function bitstring(index, n) {
    var s = index.toString(2);
    while (s.length < n) s = "0" + s;
    return s;
  }

  function top(state, k) {
    var p = probabilities(state);
    var rows = [];
    for (var i = 0; i < p.length; i++) {
      if (p[i] > 1e-12) rows.push([bitstring(i, state.n), p[i]]);
    }
    rows.sort(function (x, y) { return y[1] - x[1] || (x[0] < y[0] ? -1 : 1); });
    return rows.slice(0, k);
  }

  function mulberry32(seed) {
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6d2b79f5) >>> 0;
      var t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function sample(state, shots, seed) {
    var p = probabilities(state);
    var cdf = new Float64Array(p.length);
    var run = 0;
    for (var i = 0; i < p.length; i++) { run += p[i]; cdf[i] = run; }
    var rand = mulberry32(seed);
    var counts = {};
    for (var s = 0; s < shots; s++) {
      var u = rand() * run;
      var lo = 0, hi = cdf.length - 1;
      while (lo < hi) {
        var mid = (lo + hi) >> 1;
        if (cdf[mid] < u) lo = mid + 1; else hi = mid;
      }
      var key = bitstring(lo, state.n);
      counts[key] = (counts[key] || 0) + 1;
    }
    return counts;
  }

  var api = {
    MAX_QUBITS: MAX_QUBITS, parse: parse, simulate: simulate,
    probabilities: probabilities, top: top, sample: sample,
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.QPCSim = api;
})(typeof window !== "undefined" ? window : globalThis);
