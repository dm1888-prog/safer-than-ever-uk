/* Lazy 3D constellation layer for SIGNAL WORLD. Instanced stars + lines. */
(function () {
  'use strict';
  if (window.STEUK_BOOT_SKY) return;
  function reduced() { return window.matchMedia('(prefers-reduced-motion: reduce)').matches; }

  var VS = '#version 300 es\nlayout(location=0) in vec3 aPos;layout(location=1) in vec3 iPos;layout(location=2) in vec3 iCol;layout(location=3) in float iGlow;' +
    'uniform mat4 uVP;uniform float uTime;uniform float uStill;out vec3 vCol;out float vG;' +
    'void main(){vCol=iCol;vG=iGlow;float s=mix(7.0+iGlow*5.0,8.0,uStill);gl_Position=uVP*vec4(aPos+iPos,1.0);gl_PointSize=s;}';
  var FS = '#version 300 es\nprecision mediump float;in vec3 vCol;in float vG;out vec4 o;uniform float uAlpha;' +
    'void main(){vec2 p=gl_PointCoord*2.0-1.0;float d=dot(p,p);if(d>1.0)discard;float a=smoothstep(1.0,0.15,d);o=vec4(vCol*(0.75+vG*0.45),a*uAlpha);}';
  var LVS = '#version 300 es\nlayout(location=0) in vec3 aPos;layout(location=1) in vec3 aCol;uniform mat4 uVP;out vec3 vCol;void main(){vCol=aCol;gl_Position=uVP*vec4(aPos,1.0);}';
  var LFS = '#version 300 es\nprecision mediump float;in vec3 vCol;out vec4 o;uniform float uAlpha;void main(){o=vec4(vCol,uAlpha);}';

  var STAGE_COL = {
    Reported: [0.36, 1.0, 0.94], Arrested: [1.0, 0.88, 0.29], Charged: [1.0, 0.45, 0.95],
    Convicted: [0.36, 1.0, 0.54], Sentenced: [1.0, 0.78, 0.28]
  };

  function compile(gl, type, src) {
    var s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) || 'shader');
    return s;
  }
  function program(gl, vs, fs) {
    var p = gl.createProgram();
    gl.attachShader(p, compile(gl, gl.VERTEX_SHADER, vs));
    gl.attachShader(p, compile(gl, gl.FRAGMENT_SHADER, fs));
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p) || 'link');
    return p;
  }

  function follows() {
    try { return JSON.parse(localStorage.getItem('steuk_follow_v1') || '{}'); } catch (e) { return {}; }
  }

  function boot() {
    if (!window.STEUK_SIGNAL || !window.STEUK_SIGNAL.attachSky) return;
    var canvas = document.getElementById('signal');
    if (!canvas) return;
    var gl = canvas.getContext('webgl2');
    if (!gl) return;
    var load = function () {
      var data = window.STEUK_CONST;
      if (!data) return;
      var still = reduced();
      var pts = [];
      var lines = [];
      var meta = [];
      var fol = follows();
      (data.constellations || []).forEach(function (c) {
        var lit = fol[c.id] ? 1 : 0;
        (c.stars || []).forEach(function (s, i) {
          var col = STAGE_COL[s.stage] || STAGE_COL.Reported;
          var glow = lit ? 1 : (s.stage === c.stage ? 0.45 : 0.1);
          pts.push(s.sx, s.sy, s.sz, col[0], col[1], col[2], glow);
          meta.push({ c: c, s: s });
          if (i) {
            var p = c.stars[i - 1];
            var lc = lit ? [1.0, 0.88, 0.4] : [0.45, 0.7, 0.85];
            lines.push(p.sx, p.sy, p.sz, lc[0], lc[1], lc[2], s.sx, s.sy, s.sz, lc[0], lc[1], lc[2]);
          }
        });
        if (lit) {
          lines.push(c.stars[0].sx, 0.4, c.stars[0].sz, 1.0, 0.88, 0.35, c.stars[0].sx, c.stars[0].sy, c.stars[0].sz, 1.0, 0.88, 0.35);
        }
      });
      var n = meta.length;
      if (!n) return;
      var prog, lineP;
      try { prog = program(gl, VS, FS); lineP = program(gl, LVS, LFS); } catch (e) { return; }
      var quad = new Float32Array([0, 0, 0]);
      var vao = gl.createVertexArray();
      gl.bindVertexArray(vao);
      var bp = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, bp); gl.bufferData(gl.ARRAY_BUFFER, quad, gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
      var inst = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, inst);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(pts), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 28, 0); gl.vertexAttribDivisor(1, 1);
      gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 3, gl.FLOAT, false, 28, 12); gl.vertexAttribDivisor(2, 1);
      gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 1, gl.FLOAT, false, 28, 24); gl.vertexAttribDivisor(3, 1);
      var lvao = gl.createVertexArray();
      gl.bindVertexArray(lvao);
      var lb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, lb);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(lines), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 24, 0);
      gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 24, 12);
      gl.bindVertexArray(null);

      window.STEUK_SIGNAL.attachSky(function (vp, isStill, t, paper) {
        gl.useProgram(lineP);
        gl.uniformMatrix4fv(gl.getUniformLocation(lineP, 'uVP'), false, vp);
        gl.uniform1f(gl.getUniformLocation(lineP, 'uAlpha'), paper ? 0.55 : 0.7);
        gl.bindVertexArray(lvao);
        gl.drawArrays(gl.LINES, 0, (lines.length / 6) | 0);
        gl.useProgram(prog);
        gl.uniformMatrix4fv(gl.getUniformLocation(prog, 'uVP'), false, vp);
        gl.uniform1f(gl.getUniformLocation(prog, 'uTime'), isStill ? 0 : t);
        gl.uniform1f(gl.getUniformLocation(prog, 'uStill'), isStill || still ? 1 : 0);
        gl.uniform1f(gl.getUniformLocation(prog, 'uAlpha'), paper ? 0.9 : 0.95);
        gl.bindVertexArray(vao);
        gl.drawArraysInstanced(gl.POINTS, 0, 1, n);
        gl.bindVertexArray(null);
      });
      window.STEUK_SKY_STARS = n;
      window.STEUK_SKY_CASES = (data.constellations || []).length;

      if ((document.body.getAttribute('data-mode') || '') === 'cases') {
        canvas.style.pointerEvents = 'auto';
        canvas.addEventListener('click', function (ev) {
          var rect = canvas.getBoundingClientRect();
          var x = ev.clientX - rect.left, y = ev.clientY - rect.top;
          var best = null, bestD = 28;
          meta.forEach(function (m) {
            var sx = rect.width * (0.5 + m.s.sx / 90);
            var sy = rect.height * (0.22 + (28 - m.s.sy) / 80);
            var d = Math.hypot(sx - x, sy - y);
            if (d < bestD) { bestD = d; best = m; }
          });
          if (!best) return;
          var root = document.body.getAttribute('data-root') || '';
          location.href = root + best.s.href;
        });
      }
    };
    if (window.STEUK_CONST) load();
    else {
      var s = document.createElement('script');
      var root = document.body.getAttribute('data-root') || '';
      var ver = document.body.getAttribute('data-v') || '';
      s.src = root + 'data/constellations.js' + (ver ? '?v=' + encodeURIComponent(ver) : '');
      s.onload = load;
      document.head.appendChild(s);
    }
  }

  window.STEUK_BOOT_SKY = boot;
  if (window.STEUK_SIGNAL) boot();
  else document.addEventListener('steuk-signal-ready', boot);
})();
