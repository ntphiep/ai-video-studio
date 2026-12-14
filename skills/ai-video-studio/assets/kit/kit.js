/* kit.js: the shared motion kit of the ai-video-studio HyperFrames templates (GSAP 3, no other dependency).

Load it after GSAP, build one paused timeline, hand it to Kit, register the timeline last:
  <script src="assets/kit/kit.js"></script>
  const tl = gsap.timeline({ paused: true });
  const K = Kit(tl);                         // K.S("s2") = data-start of #s2, so scene times stay in the HTML
  K.pop("#tag", K.S("s1") + 0.4);
  ...captions...
  K.capPop();
  window.__timelines["main"] = K.done();    // settles every tween; the literal assignment is what lint looks for

Every helper adds tweens to `tl` at an absolute time t (seconds); nothing reads the clock, so any frame renders alone.
Entrances use fromTo, later changes use to; a later fromTo on a property that already moves does not render early,
so a seek to any time lands on the same state. Build the tweens of one element in time order.
Clips that must run as long as the root carry data-kit-full; done() stops the build if one ends early.
HyperFrames rules the kit relies on: never point a helper at a `.clip` element (animate a child of it), and never
give an animated element a CSS `transform` (tilt it with the CSS `rotate` property, as the templates do).

Helpers (sel = CSS selector, element or list; opts are optional):
  entrances   pop(sel,t)  drop(sel,t)  slide(sel,t,{from})  blurIn(sel,t)  stamp(sel,t,{rot})  iris(sel,t)
  text        words(sel,t,{mode:"ink"|"blur"|"rise", stagger, times})  type(sel,t,{cps})  count(sel,t,d,a,b,{locale})
  ink         ring(target,{x,y,rx,ry},t)  marker(target,[[x,y,w,h]],t)  sweep(sel,t)  flip(a,b,t)
  sound       wave(sel,t,d,{peaks}): waveform bars that move while a clip plays
  camera      cam(world,t,d,{x,y,s})  push(target,t,d,{from,to})  focus(target,[x,y,w,h],t,d)  read(target,[x,y,w,h],t,d,{lh})  kenBurns(target,t,d)
              shake(sel,t,{amp})  whip(out,in,t,{dir})
  real things photo(target): sizes a .k-frame > .k-layer > img block
              webCard(id,name,{zoom,height}) + mark(id,phrase,t,{read,lh}): the screenshot and boxes from grab_web.py
  captions    capPop(): every caption group of captions_hf.py lands with a small pop, the spoken word lifts
Coordinates of ring, marker and focus are in the image's own pixels when the .k-layer carries data-iw (image width);
otherwise in the target's CSS pixels.
*/
(function () {
  const CSS = `
.k-photo { position:absolute; background:#fff; padding:14px 14px 54px; box-shadow:12px 14px 0 var(--ink, #111); }
.k-frame { position:relative; overflow:hidden; background:#ddd; }
.k-layer { position:absolute; left:0; top:0; transform-origin:0 0; }
.k-layer > img { display:block; width:100%; height:auto; }
.k-cred { position:absolute; left:14px; right:14px; bottom:8px; font-size:32px; font-weight:500; line-height:1.2;
  color:#444; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.k-ring { position:absolute; overflow:visible; pointer-events:none; }
.k-hl { position:absolute; transform-origin:0 50%; mix-blend-mode:multiply; opacity:.85; pointer-events:none; }
.k-sweep { position:absolute; top:-20%; bottom:-20%; left:0; width:38%; pointer-events:none; z-index:9;
  background:linear-gradient(90deg, rgba(255,255,255,0), rgba(255,255,255,.85), rgba(255,255,255,0)); }
.k-web { position:absolute; background:#fff; box-shadow:12px 14px 0 var(--ink, #111); }
.k-web .k-url { font-size:28px; font-weight:500; background:#ecebe6; color:#222; padding:10px 18px;
  border-bottom:2px solid var(--ink, #111); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.k-web .k-url b { color:var(--accent3, #0078BF); }
.k-w { display:inline-block; }
.cap .box > span { display:inline-block; }`;
  if (!document.getElementById("k-style")) {
    const s = document.createElement("style");
    s.id = "k-style";
    s.textContent = CSS;
    document.head.appendChild(s);
  }

  const $$ = s => typeof s === "string" ? [...document.querySelectorAll(s)] : s && s.length !== undefined ? [...s] : [s];
  const $ = s => $$(s)[0];
  const NS = "http://www.w3.org/2000/svg";

  window.Kit = function (tl, opt = {}) {
    const root = document.querySelector("[data-composition-id]");
    const W = () => root.clientWidth || +root.dataset.width;
    const H = () => root.clientHeight || +root.dataset.height;
    const K = { tl, W, H };

    // every tween goes through FT (fromTo) or TO (to, set): a later fromTo on a property that already has a tween
    // gets immediateRender: false, so its from-state never overwrites the earlier tween at build time and every
    // seek (forward, backward, a jump) lands on the same frame. Build the tweens of one element in time order.
    const seen = new WeakMap(), SKIP = new Set(["duration", "ease", "stagger", "onUpdate", "onComplete", "yoyo", "repeat",
      "immediateRender", "keyframes", "transformOrigin"]);
    const props = v => Object.keys(v).filter(k => !SKIP.has(k)).flatMap(k => k === "scale" ? ["scaleX", "scaleY"] : [k]);
    const note = (els, ps) => els.forEach(el => { let m = seen.get(el); if (!m) seen.set(el, m = new Set()); ps.forEach(q => m.add(q)); });
    const had = (els, ps) => els.some(el => { const m = seen.get(el); return m && ps.some(q => m.has(q)); });
    const FT = (target, from, to, at) => {
      const els = $$(target), ps = props(from);
      const v = had(els, ps) ? { ...to, immediateRender: false } : to;
      note(els, ps);
      return tl.fromTo(target, from, v, at);
    };
    const TO = (target, vars, at) => {
      note($$(target), vars.keyframes ? vars.keyframes.flatMap(props) : props(vars));
      return tl.to(target, vars, at);
    };
    const SET = (target, vars, at) => { note($$(target), props(vars)); return tl.set(target, vars, at); };

    // start time of a timed element, read from its data-start, so retiming a scene is one edit in the HTML
    const num = (id, key) => {
      const el = document.getElementById(id), v = el ? parseFloat(el.dataset[key]) : NaN;
      if (!el || Number.isNaN(v)) throw new Error(`kit: #${id} has no numeric data-${key}`);
      return v;
    };
    K.S = id => num(id, "start");
    // its data-duration, and its end (start + duration): use them for any tween that should last as long as a scene
    K.D = id => num(id, "duration");
    K.E = id => K.S(id) + K.D(id);

    // ---------- entrances ----------
    // scale up with overshoot (back ease), several targets 70 ms apart
    K.pop = (sel, t, o = {}) => {
      const { d = 0.5, from = 0.4, stagger = 0.07 } = o;
      $$(sel).forEach((el, i) => {
        FT(el, { scale: from }, { scale: 1, duration: d, ease: "back.out(1.9)" }, t + i * stagger);
        FT(el, { opacity: 0 }, { opacity: 1, duration: 0.12, ease: "none" }, t + i * stagger);
      });
      return K;
    };
    // a paper scrap dropped on the board: falls, squashes on contact, settles
    K.drop = (sel, t, o = {}) => {
      const { stagger = 0.08, h = 170 } = o;
      $$(sel).forEach((el, i) => {
        const at = t + i * stagger;
        FT(el, { y: -h, rotation: 8, scaleX: 1.06, scaleY: 0.94, opacity: 0 },
          { y: 0, rotation: 0, scaleX: 1.06, scaleY: 0.9, opacity: 1, duration: 0.28, ease: "power2.in" }, at);
        TO(el, { y: -7, scaleX: 0.98, scaleY: 1.03, duration: 0.12, ease: "power2.out" }, at + 0.28);
        TO(el, { y: 0, scaleX: 1, scaleY: 1, duration: 0.14, ease: "power2.inOut" }, at + 0.4);
      });
      return K;
    };
    // slide in from a side, lands on a long expo tail with a short blur
    K.slide = (sel, t, o = {}) => {
      const { from = "left", dist = 260, d = 0.55, stagger = 0.08 } = o;
      const v = { left: [-dist, 0], right: [dist, 0], top: [0, -dist], bottom: [0, dist] }[from];
      $$(sel).forEach((el, i) => FT(el, { x: v[0], y: v[1], opacity: 0, filter: "blur(10px)" },
        { x: 0, y: 0, opacity: 1, filter: "blur(0px)", duration: d, ease: "expo.out" }, t + i * stagger));
      return K;
    };
    K.blurIn = (sel, t, o = {}) => {
      const { d = 0.2, stagger = 0.06 } = o;
      $$(sel).forEach((el, i) => FT(el, { opacity: 0, filter: "blur(8px)" },
        { opacity: 1, filter: "blur(0px)", duration: d, ease: "power4.out" }, t + i * stagger));
      return K;
    };
    // rubber stamp: lands big and turned, squashes, then the frame shakes (o.shake = the element to shake)
    K.stamp = (sel, t, o = {}) => {
      const { rot = -12, shake = null, amp = 14 } = o;
      FT(sel, { scale: 2.4, rotation: rot - 18, opacity: 0 },
        { scale: 0.9, rotation: rot, opacity: 1, duration: 0.2, ease: "power4.in" }, t);
      TO(sel, { scale: 1, duration: 0.16, ease: "back.out(3)" }, t + 0.2);
      if (shake) K.shake(shake, t + 0.19, { amp });
      return K;
    };
    // circle mask opening from a point (x, y in % of the element)
    K.iris = (sel, t, o = {}) => {
      const { d = 0.55, x = "50%", y = "50%" } = o;
      FT(sel, { clipPath: `circle(0% at ${x} ${y})` },
        { clipPath: `circle(150% at ${x} ${y})`, duration: d, ease: "power3.inOut" }, t);
      return K;
    };

    // ---------- text ----------
    // split the text of sel into word spans once (inner tags such as <b> stay whole); returns the spans
    const split = el => {
      if (el.dataset.kSplit) return [...el.querySelectorAll(".k-w")];
      el.dataset.kSplit = "1";
      const walk = node => [...node.childNodes].forEach(n => {
        if (n.nodeType === 3) {
          const parts = n.textContent.split(/(\s+)/);
          const frag = document.createDocumentFragment();
          parts.forEach(p => {
            if (!p) return;
            if (/^\s+$/.test(p)) frag.appendChild(document.createTextNode(p));
            else { const s = document.createElement("span"); s.className = "k-w"; s.textContent = p; frag.appendChild(s); }
          });
          n.replaceWith(frag);
        } else if (n.nodeType === 1 && !n.classList.contains("k-w")) {
          if (n.children.length || n.childNodes.length > 1) walk(n);
          else n.classList.add("k-w");
        }
      });
      walk(el);
      return [...el.querySelectorAll(".k-w")];
    };
    // kinetic type: words arrive one by one; o.times = one absolute time per word (from voice.json) overrides stagger
    //   ink: from a light grey to the text colour, no movement   blur: 6 px blur to sharp   rise: up 40 px with a pop
    K.words = (sel, t, o = {}) => {
      const { mode = "ink", stagger = 0.09, times = null } = o;
      $$(sel).forEach(el => split(el).forEach((w, i) => {
        const at = times ? times[Math.min(i, times.length - 1)] : t + i * stagger;
        if (mode === "ink") FT(w, { opacity: 0.18 }, { opacity: 1, duration: 0.14, ease: "power2.out" }, at);
        else if (mode === "blur") FT(w, { opacity: 0, filter: "blur(6px)" },
          { opacity: 1, filter: "blur(0px)", duration: 0.14, ease: "power2.out" }, at);
        else FT(w, { opacity: 0, y: 40, scale: 0.8 }, { opacity: 1, y: 0, scale: 1, duration: 0.4, ease: "back.out(2)" }, at);
      }));
      return K;
    };
    // typewriter: characters appear cps per second
    K.type = (sel, t, o = {}) => {
      const { cps = 22 } = o, el = $(sel);
      if (!el.dataset.kType) {
        el.dataset.kType = "1";
        const txt = el.textContent;
        el.textContent = "";
        [...txt].forEach(c => { const s = document.createElement("span"); s.textContent = c; el.appendChild(s); });
      }
      [...el.children].forEach((s, i) => FT(s, { opacity: 0 }, { opacity: 1, duration: 0.01, ease: "none" }, t + i / cps));
      return K;
    };
    // count-up: the number in sel rolls from a to b over d seconds, formatted for the locale (vi: 384.400, en: 384,400)
    K.count = (sel, t, d, a, b, o = {}) => {
      const { locale = document.documentElement.lang || "vi", decimals = 0, prefix = "", suffix = "" } = o;
      const el = $(sel), fmt = new Intl.NumberFormat(locale, { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
      const p = { v: a }, put = () => { el.textContent = prefix + fmt.format(p.v) + suffix; };
      put();
      FT(p, { v: a }, { v: b, duration: d, ease: "power3.out", onUpdate: put, onComplete: put }, t);
      return K;
    };

    // ---------- ink on real things ----------
    const layerOf = target => { const el = $(target); return el.classList.contains("k-layer") ? el : el.querySelector(".k-layer") || el; };
    // scale from image px to the layer's CSS px (1 when the layer has no data-iw)
    const kOf = layer => layer.dataset.iw ? layer.offsetWidth / +layer.dataset.iw : 1;
    // pen ring drawn around a point; returns the svg
    K.ring = (target, b, t, o = {}) => {
      const { color = "var(--accent, #E5197F)", width = 8, d = 0.45, tilt = -6 } = o;
      const L = layerOf(target), k = kOf(L);
      const cx = b.x * k, cy = b.y * k, rx = (b.rx || 60) * k, ry = (b.ry || b.rx || 60) * k;
      const svg = document.createElementNS(NS, "svg"), e = document.createElementNS(NS, "ellipse"), m = width + 12;
      svg.setAttribute("class", "k-ring");
      svg.setAttribute("width", rx * 2 + m * 2); svg.setAttribute("height", ry * 2 + m * 2);
      Object.assign(svg.style, { left: cx - rx - m + "px", top: cy - ry - m + "px" });
      [["cx", rx + m], ["cy", ry + m], ["rx", rx], ["ry", ry], ["transform", `rotate(${tilt} ${rx + m} ${ry + m})`],
        ["pathLength", 100], ["fill", "none"], ["stroke-width", width], ["stroke-linecap", "round"],
        ["stroke-dasharray", "100 120"]].forEach(([a, v]) => e.setAttribute(a, v));
      e.style.stroke = color;
      svg.appendChild(e); L.appendChild(svg);
      // the dash (100 of a path length of 100) slides from hidden (offset 100) to a closed ring (offset 0)
      FT(e, { attr: { "stroke-dashoffset": 100 } }, { attr: { "stroke-dashoffset": 0 }, duration: d, ease: "power2.inOut" }, t);
      return svg;
    };
    // highlighter strokes drawn left to right over boxes [x, y, w, h], one after another
    K.marker = (target, boxes, t, o = {}) => {
      const { color = "var(--highlight, #FFE800)", d = 0.35, ease = "power2.inOut" } = o;
      const L = layerOf(target), k = kOf(L);
      boxes.forEach(([x, y, w, h], i) => {
        const m = document.createElement("i");
        m.className = "k-hl";
        Object.assign(m.style, { left: x * k - 4 + "px", top: (y + h * 0.1) * k + "px", width: w * k + 8 + "px",
          height: h * 0.88 * k + "px", background: color });
        L.appendChild(m);
        FT(m, { scaleX: 0 }, { scaleX: 1, duration: d, ease }, t + i * d * 0.8);
      });
      return K;
    };
    // a band of light crosses the element (it needs position and overflow hidden)
    K.sweep = (sel, t, o = {}) => {
      const { d = 0.6 } = o;
      $$(sel).forEach(el => {
        const s = document.createElement("i"); s.className = "k-sweep"; el.appendChild(s);
        FT(s, { xPercent: -130, skewX: -20 }, { xPercent: 300, skewX: -20, duration: d, ease: "power2.inOut" }, t);
      });
      return K;
    };
    // card a turns away on Y, card b turns in where it was (both stacked in one parent with perspective)
    K.flip = (a, b, t, o = {}) => {
      const { d = 0.5 } = o;
      FT(a, { rotationY: 0 }, { rotationY: 90, duration: d * 0.45, ease: "power3.in" }, t);
      FT(b, { rotationY: -90, opacity: 0 }, { rotationY: 0, opacity: 1, duration: d * 0.55, ease: "expo.out" }, t + d * 0.45);
      return K;
    };

    // audio waveform bars (children of sel) that move only while a clip plays, from t over d seconds.
    // o.peaks = loudness per 1/30 s (0..1) of the real clip, e.g. "0.58,0.98,1,0.5"; without it a fixed pattern.
    K.wave = (sel, t, d, o = {}) => {
      const el = $(sel), bars = [...el.children], fps = o.fps || 30, rest = o.rest || 0.18;
      const pk = typeof o.peaks === "string" ? o.peaks.split(",").map(Number) : o.peaks || null;
      const p = { v: 0 }, put = () => {
        const T = p.v, on = T > 0 && T < d;
        bars.forEach((b, i) => {
          const a = !on ? 0 : pk ? pk[Math.min(pk.length - 1, Math.floor(T * fps))] : 0.6 + 0.4 * Math.sin(T * 9);
          const wob = 0.55 + 0.45 * Math.abs(Math.sin(T * 23 + i * 1.7) * Math.sin(T * 7 + i * 0.6));
          b.style.transform = `scaleY(${(rest + (1 - rest) * a * wob).toFixed(3)})`;
        });
      };
      put();
      FT(p, { v: 0 }, { v: d + 0.001, duration: d + 0.001, ease: "none", onUpdate: put, onComplete: put }, t);
      return K;
    };

    // ---------- camera ----------
    // move the camera over a large board: board point (x, y) to the frame centre at scale s.
    // Layers inside the board with data-depth (0..1) trail the camera for parallax (0.5 = half speed).
    // A move that starts before the previous one on the same board ends cuts the previous one short, so two camera
    // tweens never overlap (overlapping tweens on one property give a frame that depends on the seek direction).
    const camState = new WeakMap();
    K.cam = (world, t, d, p, o = {}) => {
      const { ease = "power3.inOut" } = o, s = p.s || 1, el = $(world), r = (p.r || 0) * Math.PI / 180;
      // GSAP applies translate, then rotate, then scale around the origin 0 0: centre R(r) * s * (x, y)
      const qx = p.x * s, qy = p.y * s;
      const pose = { x: W() / 2 - (qx * Math.cos(r) - qy * Math.sin(r)), y: H() / 2 - (qx * Math.sin(r) + qy * Math.cos(r)),
        scale: s, rotation: p.r || 0 };
      const prev = camState.get(el);
      if (prev && t < prev.end) prev.tweens.forEach(tw => tw.duration(Math.max(0.001, t - prev.start)));
      gsap.set(el, { transformOrigin: "0 0" });
      const first = d <= 0 || !prev, tweens = [first ? SET(el, pose, t) : TO(el, { ...pose, duration: d, ease }, t)];
      el.querySelectorAll("[data-depth]").forEach(l => {
        const z = +l.dataset.depth, v = { x: (p.x - W() / 2) * (1 - z), y: (p.y - H() / 2) * (1 - z) };
        tweens.push(first ? SET(l, v, t) : TO(l, { ...v, duration: d, ease }, t));
      });
      camState.set(el, { start: t, end: t + Math.max(0, d), tweens: first ? [] : tweens });
      return K;
    };
    // size a .k-frame > .k-layer > img block: the layer covers the frame (or fits it with o.fit = "contain"),
    // using data-iw and data-ih (image px) on the layer, so nothing waits for the image to load
    const frac = v => v === undefined || v === "" ? 0.5 : +v;   // data-fx / data-fy, 0 = left or top edge
    K.photo = (target, o = {}) => {
      const { fit = "cover" } = o;
      $$(target).forEach(f => {
        const frame = f.classList.contains("k-frame") ? f : f.querySelector(".k-frame"), L = frame.querySelector(".k-layer");
        const fw = frame.offsetWidth, fh = frame.offsetHeight, iw = +L.dataset.iw, ih = +L.dataset.ih;
        if (!iw || !ih) return;
        const r = fit === "contain" ? Math.min(fw / iw, fh / ih) : Math.max(fw / iw, fh / ih);
        Object.assign(L.style, { width: iw * r + "px", height: ih * r + "px",
          left: (fw - iw * r) * frac(L.dataset.fx) + "px", top: (fh - ih * r) * frac(L.dataset.fy) + "px" });
      });
      return K;
    };
    // Ken Burns push or pan on the layer of an image: from and to are {s, x, y} (scale, offset in frame px)
    // The zoom is about the frame centre; the offsets are clamped so an image edge never enters the frame.
    K.push = (target, t, d, o = {}) => {
      const { from = { s: 1, x: 0, y: 0 }, to = { s: 1.12, x: 0, y: 0 }, ease = "power1.inOut" } = o, L = layerOf(target);
      const fr = L.parentElement, fw = fr.offsetWidth, fh = fr.offsetHeight, ox = L.offsetLeft, oy = L.offsetTop;
      const cx = fw / 2 - ox, cy = fh / 2 - oy, lw = L.offsetWidth, lh = L.offsetHeight;
      const clamp = (v, lo, hi) => lo > hi ? (lo + hi) / 2 : Math.min(hi, Math.max(lo, v));
      // origin 0 0 (as focus and read use), so the three compose on one layer
      const pose = q => ({ scale: q.s, x: clamp((q.x || 0) + cx * (1 - q.s), fw - ox - lw * q.s, -ox),
        y: clamp((q.y || 0) + cy * (1 - q.s), fh - oy - lh * q.s, -oy) });
      gsap.set(L, { transformOrigin: "0 0" });
      FT(L, pose(from), { ...pose(to), duration: d, ease }, t);
      return K;
    };
    // Ken Burns with a seeded direction (index i): alternates push in, push out and pans, so a slideshow never repeats
    K.kenBurns = (target, t, d, i = 0, o = {}) => {
      const { amount = 0.1 } = o, a = amount, moves = [
        [{ s: 1, x: 0, y: 0 }, { s: 1 + a, x: -20, y: -10 }], [{ s: 1 + a, x: 30, y: 0 }, { s: 1.02, x: -30, y: 0 }],
        [{ s: 1.04, x: 0, y: 30 }, { s: 1 + a * 1.2, x: 0, y: -30 }], [{ s: 1 + a * 1.3, x: -10, y: -20 }, { s: 1.02, x: 20, y: 10 }]];
      const [from, to] = moves[i % moves.length];
      return K.push(target, t, d, { from, to, ease: "none" });
    };
    // camera push onto one box [x, y, w, h] of the image (image px): the box ends centred, filling `fill` of the frame
    K.focus = (target, box, t, d, o = {}) => {
      const { fill = 0.7, ease = "power3.inOut", max = 3 } = o, L = layerOf(target), k = kOf(L), fr = L.parentElement;
      const [x, y, w, h] = box.map(v => v * k), fw = fr.offsetWidth, fh = fr.offsetHeight;
      const s = Math.min(max, fill * Math.min(fw / w, fh / h));
      gsap.set(L, { transformOrigin: "0 0" });
      const ox = L.offsetLeft, oy = L.offsetTop, lw = L.offsetWidth * s, lh = L.offsetHeight * s;
      // centre the box, but never pull an image edge into the frame
      const clamp = (v, lo, hi) => lo > hi ? (lo + hi) / 2 : Math.min(hi, Math.max(lo, v));
      const tx = clamp(fw / 2 - ox - (x + w / 2) * s, fw - ox - lw, -ox), ty = clamp(fh / 2 - oy - (y + h / 2) * s, fh - oy - lh, -oy);
      TO(L, { scale: s, x: tx, y: ty, duration: d, ease }, t);
      return K;
    };
    // reading pan for a screenshot line: zoom until the line box [x, y, w, h] (image px) is o.lh px tall on screen,
    // arrive at its start by t (o.lead seconds before), then pan to its end over d, the speed of a highlighter
    K.read = (target, box, t, d, o = {}) => {
      const { lh = 60, pad = 36, lead = 0.5, max = 8 } = o, L = layerOf(target), k = kOf(L), fr = L.parentElement;
      const [x, y, w, h] = box.map(v => v * k), fw = fr.offsetWidth, fh = fr.offsetHeight, s = Math.min(max, lh / h);
      gsap.set(L, { transformOrigin: "0 0" });
      const ox = L.offsetLeft, oy = L.offsetTop, lw = L.offsetWidth * s, lh2 = L.offsetHeight * s;
      const clamp = (v, lo, hi) => lo > hi ? (lo + hi) / 2 : Math.min(hi, Math.max(lo, v));
      const cx = v => clamp(v, fw - ox - lw, -ox), ty = clamp(fh / 2 - oy - (y + h / 2) * s, fh - oy - lh2, -oy);
      let x0 = pad - ox - x * s, x1 = fw - pad - ox - (x + w) * s;
      if (x1 >= x0) x0 = x1 = fw / 2 - ox - (x + w / 2) * s;             // the whole line fits: centre it, no pan
      TO(L, { scale: s, x: cx(x0), y: ty, duration: lead, ease: "power3.inOut" }, t - lead);
      if (x1 !== x0) TO(L, { x: cx(x1), duration: d, ease: "none" }, t);
      return K;
    };
    // impact shake that decays over d seconds (deterministic, no random)
    K.shake = (sel, t, o = {}) => {
      const { amp = 14, d = 0.3, n = 8 } = o;
      const kf = [];
      for (let i = 1; i <= n; i++) {
        const a = amp * (1 - i / n);
        kf.push({ x: a * Math.sin(i * 2.7), y: a * Math.cos(i * 3.1), duration: d / n, ease: "none" });
      }
      TO(sel, { keyframes: kf }, t);
      TO(sel, { x: 0, y: 0, duration: 0.01 }, t + d);
      return K;
    };
    // whip transition between two scene wrappers (children of the scene clips, never the clips themselves)
    K.whip = (out, inn, t, o = {}) => {
      const { dir = "left", d = 0.32 } = o, sx = dir === "left" ? -1 : dir === "right" ? 1 : 0, sy = dir === "up" ? -1 : dir === "down" ? 1 : 0;
      const dx = W() * 0.7 * sx, dy = H() * 0.5 * sy;
      if (out) TO(out, { x: dx, y: dy, filter: "blur(18px)", opacity: 0, duration: d, ease: "power3.in" }, t);
      if (inn) FT(inn, { x: -dx, y: -dy, filter: "blur(18px)", opacity: 0 },
        { x: 0, y: 0, filter: "blur(0px)", opacity: 1, duration: d * 1.6, ease: "expo.out" }, t + d * 0.6);
      return K;
    };

    // ---------- real web text (grab_web.py writes assets/web/<name>.png and window.WEB in assets/web/web.js) ----------
    // fills #id with the URL strip and the screenshot; width = shown width in px (default: the element's width)
    K.webCard = (id, name, o = {}) => {
      const m = (window.WEB || {})[name], el = $("#" + id);
      if (!m) throw new Error(`kit webCard: no WEB["${name}"]; run grab_web.py and load assets/web/web.js`);
      // zoom > 1 shows the text larger than the card and crops it; focus() or mark() then pans to the phrase
      const width = o.width || el.offsetWidth || 760, zoom = o.zoom || 1, host = m.url.replace(/^https?:\/\//, "");
      const fh = o.height || Math.round(m.h * width * zoom / m.w);
      const cut = host.indexOf("/");
      el.classList.add("k-web");
      const esc = v => v.replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
      const dec = v => { try { return decodeURI(v); } catch (e) { return v; } };   // a stray % must not stop the build
      el.innerHTML = `<div class="k-url"><b>${esc(cut < 0 ? host : host.slice(0, cut))}</b>${cut < 0 ? "" : esc(dec(host.slice(cut)))}</div>` +
        `<div class="k-frame" style="width:${width}px;height:${fh}px;background:#fff">` +
        `<div class="k-layer" data-iw="${m.w}" style="width:${width * zoom}px;height:${Math.round(m.h * width * zoom / m.w)}px">` +
        `<img src="assets/web/${name}.png" alt=""></div></div>`;
      return K;
    };
    // highlight one recorded phrase of a web card, line by line (focus and read follow its first line only)
    K.mark = (id, phrase, t, o = {}) => {
      const card = $("#" + id), name = o.name || Object.keys(window.WEB || {}).find(n => card.innerHTML.includes(`assets/web/${n}.png`));
      const boxes = ((window.WEB[name] || {}).marks || {})[phrase];
      if (!boxes) throw new Error(`kit mark: phrase not recorded for ${name}: ${phrase}`);
      // o.read = seconds: zoom until the first line is o.lh px tall (default 60, readable on a phone), then pan
      // along it while the highlighter draws; use it when the phrase is too long to show whole at that size
      if (o.read) {
        K.read(card, boxes[0], t, o.read, o);
        return K.marker(card.querySelector(".k-layer"), boxes, t, { ...o, d: o.read, ease: "none" });  // the pan's speed
      }
      // o.focus = seconds: the card first pans and zooms onto the phrase's first line over that time, ending at t
      if (o.focus) K.focus(card, boxes[0], t - o.focus, o.focus, { fill: o.fill || 0.9 });
      return K.marker(card.querySelector(".k-layer"), boxes, t, o);
    };

    // ---------- captions (written by captions_hf.py between /*CAPTION_TL*/ markers) ----------
    // every caption group pops in (except one on screen at 0 s, the hook) and the spoken word lifts by o.lift px.
    // No scale on a word: a scaled inline-block grows over the spaces beside it and "ta 384.400 km" reads "ta384.400km".
    K.capPop = (o = {}) => {
      const { lift = 6 } = o;
      tl.getChildren(false, true, false).forEach(tw => {
        const el = tw.targets()[0], at = tw.startTime();
        if (!el || !el.id || tw.duration() > 0) return;
        if (el.classList.contains("cap") && tw.vars.opacity === 1 && at > 0.05) {
          const box = el.querySelector(".box");
          if (box) FT(box, { scale: 0.86, y: 18 }, { scale: 1, y: 0, duration: 0.18, ease: "back.out(2.4)" }, at);
        } else if (/^w\d+-\d+$/.test(el.id) && tw.vars.color) {
          if (lift) FT(el, { y: 0 }, { y: -lift, duration: 0.08, ease: "power2.out", yoyo: true, repeat: 1 }, at);
        }
      });
      return K;
    };

    // settle every tween once (fromTo start states, counters) and return tl; the composition registers it itself,
    // as the literal window.__timelines["main"] = K.done(), which HyperFrames lint looks for
    // Clips marked data-kit-full (the board, the caption layer, the music) must last as long as the root: a longer
    // voice raises the root's data-duration, and a shorter container would hide its content from then on.
    K.done = () => {
      const end = +root.dataset.duration;
      document.querySelectorAll("[data-kit-full]").forEach(c => {
        const e = (+c.dataset.start || 0) + (+c.dataset.duration || 0);
        if (c.dataset.duration && e < end - 0.001)
          throw new Error(`kit: #${c.id} ends at ${e} s but the root runs ${end} s; run captions_hf.py (it times every data-kit-full clip) or give it data-duration="${end - (+c.dataset.start || 0)}"`);
      });
      tl.progress(1).progress(0);
      return tl;
    };
    return K;
  };
})();
