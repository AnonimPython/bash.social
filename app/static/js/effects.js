
/* CRT visual effects overlays. */
/* CRT-эффекты поверх терминала. */
(function () {
  var THEME_FX = {
    kali: [],
    macos: [],
    green: ["scanlines", "vignette"],
    amber: ["scanlines", "vignette"],
    crt: ["scanlines", "glass", "flicker", "noise"],
    dos: [],
    matrix: ["matrix", "scanlines"],
    retro: [],
    hacker: [],
    paper: [],
    solarized: [],
    phantom: ["scanlines"],
    vscode: [],
    vim: [],
    xcode: [],
    tokyonight: [],
    dracula: [],
  };

  var layers = {
    scanlines: document.querySelector(".fx-scanlines"),
    vignette: document.querySelector(".fx-vignette"),
    glass: document.querySelector(".fx-glass"),
    flicker: document.querySelector(".fx-flicker"),
  };

  var noiseCanvas = document.getElementById("fx-noise");
  var matrixCanvas = document.getElementById("fx-matrix");
  var noiseTimer = null;
  var matrixTimer = null;
  var matrixState = [];

  function applyThemeFx(name) {
    var list = THEME_FX[name] || [];
    for (var key in layers) {
      layers[key].classList.toggle("on", list.indexOf(key) !== -1);
    }
    startNoise(list.indexOf("noise") !== -1);
    startMatrix(list.indexOf("matrix") !== -1);
  }

  function startNoise(on) {
    if (on && !noiseTimer) {
      noiseTimer = setInterval(drawNoise, 110);
      drawNoise();
    } else if (!on && noiseTimer) {
      clearInterval(noiseTimer);
      noiseTimer = null;
      noiseCanvas.getContext("2d").clearRect(0, 0, noiseCanvas.width, noiseCanvas.height);
    }
  }

  function drawNoise() {
    resize(noiseCanvas);
    var ctx = noiseCanvas.getContext("2d");
    var img = ctx.createImageData(noiseCanvas.width, noiseCanvas.height);
    var data = img.data;
    for (var i = 0; i < data.length; i += 4) {
      var v = (Math.random() * 255) | 0;
      data[i] = v;
      data[i + 1] = v;
      data[i + 2] = v;
      data[i + 3] = (Math.random() * 34) | 0;
    }
    ctx.putImageData(img, 0, 0);
  }

  function startMatrix(on) {
    if (on && !matrixTimer) {
      matrixState = [];
      matrixTimer = setInterval(drawMatrix, 70);
    } else if (!on && matrixTimer) {
      clearInterval(matrixTimer);
      matrixTimer = null;
      matrixCanvas.getContext("2d").clearRect(0, 0, matrixCanvas.width, matrixCanvas.height);
    }
  }

  var GLYPHS = "01アイウエオカキクケコサシスセソ0123456789";

  function drawMatrix() {
    resize(matrixCanvas);
    var ctx = matrixCanvas.getContext("2d");
    var w = matrixCanvas.width;
    var h = matrixCanvas.height;
    var cols = Math.floor(w / 14);
    var fontSize = 13;

    ctx.fillStyle = "rgba(2, 19, 10, 0.18)";
    ctx.fillRect(0, 0, w, h);
    ctx.font = fontSize + "px monospace";

    if (matrixState.length === 0) {
      for (var i = 0; i < cols; i++) {
        matrixState.push((Math.random() * h) | 0);
      }
    }

    for (var c = 0; c < cols; c++) {
      var ch = GLYPHS[(Math.random() * GLYPHS.length) | 0];
      ctx.fillStyle = "#0f0";
      ctx.fillText(ch, c * 14, matrixState[c]);

      matrixState[c] += fontSize;
      if (matrixState[c] > h && Math.random() > 0.975) {
        matrixState[c] = (Math.random() * 40) | 0;
      }
    }
  }

  function resize(canvas) {
    var rect = canvas.getBoundingClientRect();
    var w = Math.floor(rect.width);
    var h = Math.floor(rect.height);
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w;
      canvas.height = h;
    }
  }

  window.applyThemeFx = applyThemeFx;
})();
