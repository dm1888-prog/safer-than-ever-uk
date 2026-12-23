/* SIGNAL WORLD — lazy WebGL2 voxel UK. Town centroids only. Nothing moves without a real record, or it is labelled decorative. */
(function () {
  'use strict';
  if (window.STEUK_BOOT_SIGNAL) return;

  function reduced() { return window.matchMedia('(prefers-reduced-motion: reduce)').matches; }
  function paper() { return document.documentElement.getAttribute('data-theme') !== 'dark'; }

  var VS = '#version 300 es\n' +
    'layout(location=0) in vec3 aPos;layout(location=1) in vec3 aNrm;' +
    'layout(location=2) in vec3 iPos;layout(location=3) in vec3 iCol;layout(location=4) in float iH;layout(location=5) in float iPulse;' +
    'uniform mat4 uVP;uniform vec3 uSun;uniform float uTime;uniform float uLockX;uniform float uLockZ;uniform float uLock;' +
    'out vec3 vCol;out float vLit;' +
    'void main(){float h=max(0.18,iH+iPulse*(0.35+0.25*sin(uTime*3.0+iPos.x)));' +
    'vec3 p=aPos;p.y=(p.y+0.5)*h;p+=iPos;' +
    'float lock=uLock*smoothstep(2.4,0.2,distance(iPos.xz,vec2(uLockX,uLockZ)));' +
    'vCol=mix(iCol,vec3(0.36,1.0,0.94),lock*0.85);' +
    'vLit=0.28+0.72*max(0.0,dot(normalize(aNrm),normalize(uSun)));' +
    'gl_Position=uVP*vec4(p,1.0);}';
  var FS = '#version 300 es\nprecision mediump float;in vec3 vCol;in float vLit;out vec4 o;uniform float uAlpha;' +
    'void main(){o=vec4(vCol*vLit,uAlpha);}';
  var BVS = '#version 300 es\nlayout(location=0) in vec3 aPos;uniform mat4 uVP;uniform vec3 uA;uniform vec3 uB;uniform float uW;' +
    'void main(){vec3 d=normalize(uB-uA);vec3 n=normalize(cross(d,vec3(0.0,0.0,1.0)));if(length(n)<0.1)n=vec3(1.0,0.0,0.0);' +
    'vec3 p=mix(uA,uB,aPos.y)+n*aPos.x*uW;gl_Position=uVP*vec4(p,1.0);}';
  var BFS = '#version 300 es\nprecision mediump float;uniform vec3 uCol;uniform float uAlpha;out vec4 o;void main(){o=vec4(uCol,uAlpha);}';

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
  function mul(a, b) {
    var o = new Float32Array(16);
    for (var i = 0; i < 4; i++) for (var j = 0; j < 4; j++)
      o[j * 4 + i] = a[i] * b[j * 4] + a[4 + i] * b[j * 4 + 1] + a[8 + i] * b[j * 4 + 2] + a[12 + i] * b[j * 4 + 3];
    return o;
  }
  function persp(fovy, aspect, near, far) {
    var f = 1 / Math.tan(fovy / 2), nf = 1 / (near - far);
    return new Float32Array([f / aspect, 0, 0, 0, 0, f, 0, 0, 0, 0, (far + near) * nf, -1, 0, 0, 2 * far * near * nf, 0]);
  }
  function lookAt(ex, ey, ez, tx, ty, tz) {
    var zx = ex - tx, zy = ey - ty, zz = ez - tz, zl = Math.hypot(zx, zy, zz) || 1;
    zx /= zl; zy /= zl; zz /= zl;
    var xx = zz, xy = 0, xz = -zx, xl = Math.hypot(xx, xy, xz) || 1;
    xx /= xl; xy /= xl; xz /= xl;
    var yx = zy * xz - zz * xy, yy = zz * xx - zx * xz, yz = zx * xy - zy * xx;
    return new Float32Array([
      xx, yx, zx, 0, xy, yy, zy, 0, xz, yz, zz, 0,
      -(xx * ex + xy * ey + xz * ez), -(yx * ex + yy * ey + yz * ez), -(zx * ex + zy * ey + zz * ez), 1
    ]);
  }
  function sunDir(date) {
    var rad = Math.PI / 180, d = (date.getTime() / 86400000) - 10957.5;
    var g = (357.529 + 0.98560028 * d) * rad, q = (280.459 + 0.98564736 * d) * rad;
    var L = q + (1.915 * Math.sin(g) + 0.020 * Math.sin(2 * g)) * rad;
    var e = (23.439 - 0.00000036 * d) * rad;
    var ra = Math.atan2(Math.cos(e) * Math.sin(L), Math.cos(L));
    var dec = Math.asin(Math.sin(e) * Math.sin(L));
    var gmst = (18.697374558 + 24.06570982441908 * d) % 24;
    var lat = 54.5 * rad, lon = -3.4 * rad;
    var ha = (gmst * 15 * rad + lon - ra);
    var elev = Math.asin(Math.sin(lat) * Math.sin(dec) + Math.cos(lat) * Math.cos(dec) * Math.cos(ha));
    var az = Math.atan2(-Math.sin(ha), Math.tan(dec) * Math.cos(lat) - Math.sin(lat) * Math.cos(ha));
    var y = Math.max(0.18, Math.sin(elev));
    return [Math.sin(az) * Math.cos(elev), y, Math.cos(az) * Math.cos(elev)];
  }
  function cubeMesh() {
    var p = [], n = [];
    function face(nx, ny, nz, ax, ay, az, bx, by, bz) {
      var v = [
        [-0.5, -0.5, -0.5], [0.5, -0.5, -0.5], [0.5, 0.5, -0.5], [-0.5, 0.5, -0.5],
        [-0.5, -0.5, 0.5], [0.5, -0.5, 0.5], [0.5, 0.5, 0.5], [-0.5, 0.5, 0.5]
      ];
      var idx = nx ? (nx > 0 ? [1, 5, 6, 1, 6, 2] : [4, 0, 3, 4, 3, 7])
        : ny ? (ny > 0 ? [3, 2, 6, 3, 6, 7] : [4, 5, 1, 4, 1, 0])
        : (nz > 0 ? [5, 4, 7, 5, 7, 6] : [0, 1, 2, 0, 2, 3]);
      idx.forEach(function (i) { p.push(v[i][0], v[i][1], v[i][2]); n.push(nx, ny, nz); });
    }
    face(1, 0, 0); face(-1, 0, 0); face(0, 1, 0); face(0, -1, 0); face(0, 0, 1); face(0, 0, -1);
    return { p: new Float32Array(p), n: new Float32Array(n) };
  }

  var REGION_COL = {
    Scotland: [0.22, 0.55, 0.95], 'Northern Ireland': [0.35, 0.85, 0.55], Wales: [0.95, 0.35, 0.45],
    'North East': [0.95, 0.72, 0.22], 'North West': [0.35, 0.78, 0.95], 'Yorkshire and the Humber': [0.95, 0.55, 0.25],
    'East Midlands': [0.55, 0.85, 0.35], 'West Midlands': [0.85, 0.4, 0.85], 'East of England': [0.4, 0.7, 0.55],
    London: [0.98, 0.9, 0.35], 'South East': [0.45, 0.6, 0.95], 'South West': [0.3, 0.85, 0.8]
  };

  function boot() {
    if (window.STEUK_SIGNAL_LIVE) return;
    var mode = document.body.getAttribute('data-mode') || '';
    if (mode === 'watch') return;
    var grid = window.STEUK_GRID;
    var places = window.STEUK_PLACES;
    if (!grid) return;
    if (!places) {
      var s = document.createElement('script');
      var root = document.body.getAttribute('data-root') || '';
      var ver = document.body.getAttribute('data-v') || '';
      s.src = root + 'data/place-coords.js' + (ver ? '?v=' + encodeURIComponent(ver) : '');
      s.onload = function () { if (window.STEUK_PLACES) boot(); };
      document.head.appendChild(s);
      return;
    }
    var canvas = document.getElementById('signal');
    if (!canvas) {
      canvas = document.createElement('canvas');
      canvas.id = 'signal';
      canvas.setAttribute('aria-hidden', 'true');
      document.body.insertBefore(canvas, document.body.firstChild);
    }
    var gl = canvas.getContext('webgl2', { alpha: true, antialias: false, powerPreference: 'low-power' });
    if (!gl) return;

    var hud = document.getElementById('signal-hud');
    if (!hud) {
      hud = document.createElement('aside');
      hud.id = 'signal-hud';
      hud.innerHTML = '<p class="kicker">SIGNAL WORLD</p>' +
        '<p class="sw-lock" id="sw-lock">UK ARCHIVE</p>' +
        '<p class="sw-meta" id="sw-meta">Town-level saucer cam. No street pins.</p>' +
        '<p class="sw-arrive" id="sw-arrive" hidden></p>' +
        '<p class="fine">Pulse field: archive volume, not crime rate. Last 24 hours of records in this archive.</p>' +
        '<p class="fine">Scotland is heavily represented because many rows come from the Judiciary of Scotland sentencing feed. That is coverage, not a crime rate.</p>' +
        '<button type="button" class="sw-legbtn" id="sw-legend" aria-expanded="false">Decorative vs data</button>' +
        '<div class="sw-legend" id="sw-legend-box" hidden>' +
        '<p><b>DATA</b> voxel height and pulse = last-24h archive volume by region. Scan beam and HUD = the record in view. Arrival strikes = records since your last visit. Constellation stars = real records in a linked case thread.</p>' +
        '<p><b>DECORATIVE</b> starfield, sun angle, saucer silhouette, voxel colour by region, constellation star positions. Not a danger score.</p>' +
        '<p><a href="cases.html">P500 Case Constellations</a></p>' +
        '</div>';
      document.body.appendChild(hud);
    }
    hud.hidden = false;

    var cols = grid.cols, rowsN = grid.rows, blob = grid.cells;
    var codeToRegion = {};
    Object.keys(grid.codes).forEach(function (name) { codeToRegion[grid.codes[name]] = name; });
    var land = [];
    for (var r = 0; r < rowsN; r++) for (var c = 0; c < cols; c++) {
      var ch = blob[r * cols + c];
      if (ch !== '.' && codeToRegion[ch]) land.push({ c: c, r: r, region: codeToRegion[ch] });
    }

    var mesh = cubeMesh();
    var prog = program(gl, VS, FS);
    var beamP = program(gl, BVS, BFS);
    var vao = gl.createVertexArray();
    gl.bindVertexArray(vao);
    var bp = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, bp); gl.bufferData(gl.ARRAY_BUFFER, mesh.p, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
    var bn = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, bn); gl.bufferData(gl.ARRAY_BUFFER, mesh.n, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 0, 0);
    var inst = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, inst);
    gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 3, gl.FLOAT, false, 32, 0); gl.vertexAttribDivisor(2, 1);
    gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 3, gl.FLOAT, false, 32, 12); gl.vertexAttribDivisor(3, 1);
    gl.enableVertexAttribArray(4); gl.vertexAttribPointer(4, 1, gl.FLOAT, false, 32, 24); gl.vertexAttribDivisor(4, 1);
    gl.enableVertexAttribArray(5); gl.vertexAttribPointer(5, 1, gl.FLOAT, false, 32, 28); gl.vertexAttribDivisor(5, 1);
    gl.bindVertexArray(null);

    var beamVao = gl.createVertexArray();
    gl.bindVertexArray(beamVao);
    var beamBuf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, beamBuf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, 0, 0, 1, 0, 0, -1, 1, 0, 1, 1, 0]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
    gl.bindVertexArray(null);

    var pulse = {};
    var last24 = 0;
    var now = Date.now();
    var rows = (window.STEUK_CAT && STEUK_CAT.rows) || [];
    function stamp(row) {
      var t = Date.parse(row.a || ((row.rd || row.d) + 'T12:00:00Z'));
      return isNaN(t) ? 0 : t;
    }
    rows.forEach(function (row) {
      var t = stamp(row);
      var day = (row.rd || row.d || '');
      var recent = row.a ? (now - t <= 86400000) : false;
      if (!recent && day) {
        var today = new Date();
        var iso = today.toISOString().slice(0, 10);
        var yest = new Date(today.getTime() - 86400000).toISOString().slice(0, 10);
        recent = day === iso || day === yest;
      }
      if (recent) { pulse[row.r] = (pulse[row.r] || 0) + 1; last24++; }
    });
    var maxPulse = 1;
    Object.keys(pulse).forEach(function (k) { if (pulse[k] > maxPulse) maxPulse = pulse[k]; });

    var data = new Float32Array(land.length * 8);
    land.forEach(function (cell, i) {
      var o = i * 8;
      data[o] = cell.c - cols / 2;
      data[o + 1] = 0;
      data[o + 2] = cell.r - rowsN / 2;
      var col = REGION_COL[cell.region] || [0.4, 0.7, 0.9];
      col = [Math.min(1, col[0] * 1.25), Math.min(1, col[1] * 1.25), Math.min(1, col[2] * 1.25)];
      var p = (pulse[cell.region] || 0) / maxPulse;
      data[o + 3] = col[0]; data[o + 4] = col[1]; data[o + 5] = col[2];
      data[o + 6] = 1.4 + p * 3.2;
      data[o + 7] = p;
    });
    gl.bindBuffer(gl.ARRAY_BUFFER, inst);
    gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);

    var skyDraw = null;
    var cam = { x: 0, y: 38, z: 52, tx: 0, ty: 0, tz: 0 };
    var goal = { x: 0, y: 38, z: 52, tx: 0, ty: 0, tz: 0 };
    var lock = { x: 0, z: 0, on: 0 };
    var strikes = [];
    var still = reduced();
    var running = true;
    var mobile = window.innerWidth < 800;
    var dpr = mobile ? 0.75 : Math.min(1.25, Math.max(0.75, window.devicePixelRatio || 1));
    window.STEUK_FIELD_PAUSE = true;
    var slow = 0;

    function placeOf(row) {
      if (!row) return null;
      var hit = places.places && places.places[row.l];
      if (hit && hit.grid) return hit;
      var reg = places.regions && places.regions[row.r];
      return reg || null;
    }
    function worldOf(hit) {
      if (!hit || !hit.grid) return { x: 0, z: 0 };
      return { x: hit.grid[0] - cols / 2, z: hit.grid[1] - rowsN / 2 };
    }
    function flyTo(row, instant) {
      var hit = placeOf(row);
      var w = worldOf(hit);
      goal.tx = w.x; goal.tz = w.z; goal.ty = 0.8;
      goal.x = w.x + 7; goal.y = 16; goal.z = w.z + 18;
      lock.x = w.x; lock.z = w.z;
      var loc = (hit && (hit.name || row.l)) || row.r || 'UK';
      var prec = hit && hit.precision === 'town' ? 'town centre' : 'region-level';
      var lockEl = document.getElementById('sw-lock');
      var meta = document.getElementById('sw-meta');
      if (lockEl) lockEl.textContent = String(loc).toUpperCase();
      if (meta) meta.textContent = (row.d || '') + ' · ' + (row.r || '') + ' · ' + (row.st || row.g || '') + ' · ' + prec;
      if (instant || still) {
        cam.x = goal.x; cam.y = goal.y; cam.z = goal.z;
        cam.tx = goal.tx; cam.ty = goal.ty; cam.tz = goal.tz;
      }
    }
    function scan(row) {
      if (!row) { lock.on = 0; return; }
      flyTo(row, still);
      lock.on = 1;
    }

    var prevVisit = 0;
    try { prevVisit = +localStorage.getItem('steuk_visit_v1') || 0; } catch (e) {}
    var arrived = [];
    if (prevVisit) rows.forEach(function (row) { if (stamp(row) > prevVisit) arrived.push(row); });
    var arriveEl = document.getElementById('sw-arrive');
    if (arriveEl) {
      if (!prevVisit) { arriveEl.hidden = false; arriveEl.textContent = 'FIRST DOCKING ON THIS DECK'; }
      else if (arrived.length) {
        var when = new Date(prevVisit);
        var hh = String(when.getHours()).padStart(2, '0') + ':' + String(when.getMinutes()).padStart(2, '0');
        arriveEl.hidden = false;
        arriveEl.textContent = arrived.length + ' NEW SINCE ' + hh;
        arrived.slice(0, 12).forEach(function (row, i) {
          var w = worldOf(placeOf(row));
          strikes.push({ x: w.x, z: w.z, t: still ? 1 : 0, delay: i * 0.12 });
        });
      } else {
        arriveEl.hidden = false;
        arriveEl.textContent = '0 NEW SINCE LAST VISIT';
      }
    }

    function fit() {
      var w = canvas.clientWidth || window.innerWidth, h = canvas.clientHeight || window.innerHeight;
      canvas.width = Math.max(1, (w * dpr) | 0);
      canvas.height = Math.max(1, (h * dpr) | 0);
      gl.viewport(0, 0, canvas.width, canvas.height);
    }
    fit();

    function draw(nowMs) {
      var t = nowMs * 0.001;
      if (!still) {
        cam.x += (goal.x - cam.x) * 0.06;
        cam.y += (goal.y - cam.y) * 0.06;
        cam.z += (goal.z - cam.z) * 0.06;
        cam.tx += (goal.tx - cam.tx) * 0.06;
        cam.ty += (goal.ty - cam.ty) * 0.06;
        cam.tz += (goal.tz - cam.tz) * 0.06;
      }
      gl.clearColor(paper() ? 0.95 : 0.027, paper() ? 0.94 : 0.043, paper() ? 0.89 : 0.07, 1);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.enable(gl.DEPTH_TEST);
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      var aspect = canvas.width / Math.max(1, canvas.height);
      var vp = mul(persp(0.9, aspect, 0.1, 220), lookAt(cam.x, cam.y, cam.z, cam.tx, cam.ty, cam.tz));
      var sun = sunDir(new Date());
      gl.useProgram(prog);
      gl.uniformMatrix4fv(gl.getUniformLocation(prog, 'uVP'), false, vp);
      gl.uniform3fv(gl.getUniformLocation(prog, 'uSun'), sun);
      gl.uniform1f(gl.getUniformLocation(prog, 'uTime'), still ? 0 : t);
      gl.uniform1f(gl.getUniformLocation(prog, 'uLockX'), lock.x);
      gl.uniform1f(gl.getUniformLocation(prog, 'uLockZ'), lock.z);
      gl.uniform1f(gl.getUniformLocation(prog, 'uLock'), lock.on);
      gl.uniform1f(gl.getUniformLocation(prog, 'uAlpha'), paper() ? 0.92 : 0.96);
      gl.bindVertexArray(vao);
      gl.drawArraysInstanced(gl.TRIANGLES, 0, 36, land.length);

      gl.useProgram(beamP);
      gl.uniformMatrix4fv(gl.getUniformLocation(beamP, 'uVP'), false, vp);
      gl.bindVertexArray(beamVao);
      gl.disable(gl.DEPTH_TEST);
      if (lock.on) {
        gl.uniform3f(gl.getUniformLocation(beamP, 'uA'), lock.x, 18, lock.z);
        gl.uniform3f(gl.getUniformLocation(beamP, 'uB'), lock.x, 0.2, lock.z);
        gl.uniform1f(gl.getUniformLocation(beamP, 'uW'), 0.18);
        gl.uniform3f(gl.getUniformLocation(beamP, 'uCol'), 0.36, 1.0, 0.94);
        gl.uniform1f(gl.getUniformLocation(beamP, 'uAlpha'), 0.55);
        gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      }
      strikes.forEach(function (s) {
        if (!still) s.t += 0.03;
        var u = Math.max(0, Math.min(1, s.t - s.delay));
        if (u <= 0 || u >= 1) return;
        gl.uniform3f(gl.getUniformLocation(beamP, 'uA'), s.x, 22 * (1 - u) + 8, s.z);
        gl.uniform3f(gl.getUniformLocation(beamP, 'uB'), s.x, 0.2, s.z);
        gl.uniform1f(gl.getUniformLocation(beamP, 'uW'), 0.12);
        gl.uniform3f(gl.getUniformLocation(beamP, 'uCol'), 1.0, 0.88, 0.29);
        gl.uniform1f(gl.getUniformLocation(beamP, 'uAlpha'), 0.7 * (1 - u));
        gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      });
      if (skyDraw) skyDraw(vp, still, t, paper());
      gl.bindVertexArray(null);
    }

    var voidCanvas = document.getElementById('void');
    if (voidCanvas) voidCanvas.style.opacity = '0';
    document.body.classList.add('signal-on');
    window.STEUK_SIGNAL_LIVE = true;
    window.STEUK_SIGNAL_LAND = land.length;
    window.STEUK_SIGNAL = {
      flyGrid: function (grid, instant) {
        if (!grid) return;
        var w = { x: grid[0] - cols / 2, z: grid[1] - rowsN / 2 };
        goal.tx = w.x; goal.tz = w.z; goal.ty = 0.8;
        goal.x = w.x + 7; goal.y = 16; goal.z = w.z + 18;
        lock.x = w.x; lock.z = w.z; lock.on = 1;
        if (instant || still) {
          cam.x = goal.x; cam.y = goal.y; cam.z = goal.z;
          cam.tx = goal.tx; cam.ty = goal.ty; cam.tz = goal.tz;
        }
      },
      river: function () {
        goal.tx = 0; goal.tz = 8; goal.ty = 0.2;
        goal.x = 0; goal.y = 10; goal.z = 28;
        lock.on = 1; lock.x = 0; lock.z = 8;
        if (still) { cam.x = goal.x; cam.y = goal.y; cam.z = goal.z; cam.tx = goal.tx; cam.ty = goal.ty; cam.tz = goal.tz; }
      },
      home: function () {
        goal.x = 0; goal.y = 38; goal.z = 52; goal.tx = 0; goal.ty = 0; goal.tz = 0;
        lock.on = 0;
        if (still) { cam.x = goal.x; cam.y = goal.y; cam.z = goal.z; cam.tx = 0; cam.ty = 0; cam.tz = 0; }
      },
      attachSky: function (fn) {
        skyDraw = fn;
        draw(performance.now());
      }
    };
    try { document.dispatchEvent(new Event('steuk-signal-ready')); } catch (e) {}

    var last = 0;
    function loop(nowMs) {
      if (!running) return;
      requestAnimationFrame(loop);
      if (document.hidden || document.body.classList.contains('reel-on')) return;
      if (nowMs - last < (mobile ? 50 : 33)) return;
      last = nowMs;
      var t0 = performance.now();
      draw(nowMs);
      var cost = performance.now() - t0;
      if (cost > 18) slow++; else slow = Math.max(0, slow - 1);
      if (slow > 10 && dpr > 0.75) { dpr = 0.75; slow = 0; fit(); }
    }
    draw(performance.now());
    if (!still) requestAnimationFrame(loop);
    window.addEventListener('resize', function () { fit(); if (still) draw(performance.now()); });
    document.addEventListener('visibilitychange', function () { if (!document.hidden && still) draw(performance.now()); });

    var follow = mode === 'feed' || mode === 'live' || mode === 'videos' || mode === '';
    if (mode === 'briefing') {
      var hudHide = document.getElementById('signal-hud');
      if (hudHide) hudHide.hidden = true;
    }
    function rowFrom(el) {
      if (!el) return null;
      var host = el.closest('[data-id]');
      if (!host) return null;
      var id = host.getAttribute('data-id');
      var rows = (window.STEUK_CAT && STEUK_CAT.rows) || [];
      for (var i = 0; i < rows.length; i++) if (rows[i].i === id) return rows[i];
      return { i: id, l: (host.querySelector('.where') || {}).textContent || '', r: host.getAttribute('data-region') || '', d: ((host.querySelector('time') || {}).getAttribute('datetime') || ''), g: ((host.querySelector('.stag') || {}).textContent || '') };
    }
    if (follow) {
      var io = new IntersectionObserver(function (entries) {
        var best = null, bestR = 0;
        entries.forEach(function (en) {
          if (en.isIntersecting && en.intersectionRatio >= bestR) { best = en.target; bestR = en.intersectionRatio; }
        });
        if (!best) return;
        var row = rowFrom(best);
        if (!row) return;
        if (best.querySelector && best.querySelector('.vslot')) scan(row);
        else flyTo(row, still);
      }, { threshold: [0.35, 0.6, 0.85] });
      document.querySelectorAll('article.story, #hero, .tile').forEach(function (n) { io.observe(n); });
      var feed = document.getElementById('feed');
      if (feed) {
        new MutationObserver(function () {
          feed.querySelectorAll('article.story').forEach(function (n) { io.observe(n); });
        }).observe(feed, { childList: true });
      }
    }
    document.addEventListener('pointerover', function (ev) {
      var slot = ev.target.closest('.vslot, article.story, .tile');
      if (!slot) return;
      var row = rowFrom(slot);
      if (row) scan(row);
    });
    document.addEventListener('click', function (ev) {
      if (!still) return;
      var slot = ev.target.closest('article.story, .tile, #hero');
      if (!slot) return;
      var row = rowFrom(slot);
      if (row) scan(row);
      draw(performance.now());
    });
    var legendBtn = document.getElementById('sw-legend');
    var legendBox = document.getElementById('sw-legend-box');
    if (legendBtn && legendBox) {
      legendBtn.addEventListener('click', function () {
        var open = legendBox.hidden;
        legendBox.hidden = !open;
        legendBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
      });
    }
  }

  window.STEUK_BOOT_SIGNAL = boot;
})();
