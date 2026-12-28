/*
 * aurora.js — the moving background: tall ribbons of light behind the glass.
 *
 * Plain canvas, no library. Colours live in two sprites painted once; each
 * frame only places them, so the cost stays low on older phones.
 *
 * window.Aurora.state(name)  'rest' | 'busy' | 'ok' | 'no'
 * window.Aurora.digit()      short lift when a digit is typed
 */
(function () {
    'use strict';

    const SKY = [56, 189, 248], INDIGO = [99, 102, 241], VIOLET = [168, 85, 247];
    const GREEN = [52, 211, 153], TEAL = [13, 148, 136];
    const RIBBONS = [
        { base: 0.262, height: 0.34, alpha: 0.36, sway: 12, speed: 0.20, phase: 0 },
        { base: 0.60, height: 0.48, alpha: 0.42, sway: 30, speed: 0.15, phase: 2.1 },
        { base: 0.95, height: 0.50, alpha: 0.34, sway: 34, speed: 0.12, phase: 4.4 },
    ];
    const COLUMNS = 84;
    const FRAME_MS = 1000 / 30;      // slow light needs no more; halves the blur work
    const MAX_PIXELS = 1600000;
    const TITLE_BAND = 196;          // px from the top that hold the title
    const TITLE_SHADE = 0.64;        // keeps the title above 4.5:1 contrast
    const SPEED = { busy: 3.4, ok: 1.5 };

    const canvas = document.getElementById('bg-canvas');
    const ctx = canvas.getContext('2d');
    const isStill = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const strength = document.body.classList.contains('page-gate') ? 1 : 0.6;

    const mix = (a, b, k) => a.map((v, i) => v + (b[i] - v) * k);
    const smooth = (from, to, v) => {
        const x = Math.min(1, Math.max(0, (v - from) / (to - from)));
        return x * x * (3 - 2 * x);
    };

    function paintRibbon(top, middle, bottom) {
        const w = 24, h = 256;
        const sprite = document.createElement('canvas');
        sprite.width = w;
        sprite.height = h;
        const sctx = sprite.getContext('2d');
        const image = sctx.createImageData(w, h);
        for (let y = 0; y < h; y++) {
            const v = (y + 0.5) / h;
            const colour = v < 0.55 ? mix(top, middle, v / 0.55) : mix(middle, bottom, (v - 0.55) / 0.45);
            for (let x = 0; x < w; x++) {
                const u = ((x + 0.5) / w - 0.5) * 2;
                const alpha = Math.exp(-u * u * 4.5) * Math.pow(v, 1.7) * (1 - smooth(0.86, 1, v));
                image.data.set([...colour, alpha * 255], (y * w + x) * 4);
            }
        }
        sctx.putImageData(image, 0, 0);
        return sprite;
    }

    const ribbon = paintRibbon(VIOLET, INDIGO, SKY);
    const ribbonOpen = paintRibbon(INDIGO, TEAL, GREEN);

    let width = 0, height = 0, name = 'rest', last = 0;
    let clock = 27, speed = 1, open = 0, refused = 0, lift = 0;

    function resize() {
        width = window.innerWidth;
        height = window.innerHeight;
        const scale = Math.min(window.devicePixelRatio || 1, 2, Math.sqrt(MAX_PIXELS / (width * height)));
        canvas.width = Math.round(width * scale);
        canvas.height = Math.round(height * scale);
        ctx.setTransform(scale, 0, 0, scale, 0, 0);
        draw();
    }

    function drawColumn(r, u) {
        const s = clock * r.speed;
        const x = (u + 0.075 * Math.sin(u * 7 + s * 1.3 + r.phase) + 0.028 * Math.sin(u * 19 - s * 2)) * width;
        const y = r.base * height - lift * 10
            + r.sway * (Math.sin(u * 5 + s * 1.6 + r.phase) + 0.4 * Math.sin(u * 12 - s * 2.2));
        const shimmer = 0.7 + 0.3 * Math.sin(u * 41 + r.phase + s * 3) * Math.sin(u * 23 - s * 2);
        const swell = 0.55 + 0.45 * (0.5 + 0.5 * Math.sin(u * 4.5 - s * 1.4 + r.phase));
        // Where a ribbon folds, columns bunch up: thin them out so they never add up to white.
        const spread = Math.abs(1 + 0.525 * Math.cos(u * 7 + s * 1.3 + r.phase) + 0.532 * Math.cos(u * 19 - s * 2));
        const alpha = r.alpha * strength * shimmer * swell * Math.min(1, 0.3 + 0.7 * spread)
            * (1 + lift * 0.5 + open * 0.25) * (1 - refused * 0.6);
        const w = width / COLUMNS * 8;
        const h = r.height * height * (0.72 + 0.28 * shimmer) * (1 + lift * 0.12);
        if (open < 1) {
            ctx.globalAlpha = Math.min(1, alpha * (1 - open));
            ctx.drawImage(ribbon, x - w / 2, y - h, w, h);
        }
        if (open > 0) {
            ctx.globalAlpha = Math.min(1, alpha * open);
            ctx.drawImage(ribbonOpen, x - w / 2, y - h, w, h);
        }
    }

    function shadeTitle() {
        const shade = ctx.createLinearGradient(0, 0, 0, TITLE_BAND);
        for (let i = 0; i <= 12; i++) {
            const y = i / 12;
            shade.addColorStop(y, `rgba(0,0,0,${TITLE_SHADE * smooth(-0.1, 0.42, y) * (1 - smooth(0.7, 1, y))})`);
        }
        ctx.globalAlpha = 1;
        ctx.globalCompositeOperation = 'destination-out';
        ctx.fillStyle = shade;
        ctx.fillRect(0, 0, width, TITLE_BAND);
    }

    function draw() {
        ctx.globalAlpha = 1;
        ctx.globalCompositeOperation = 'source-over';
        ctx.clearRect(0, 0, width, height);
        ctx.globalCompositeOperation = 'lighter';
        for (const r of RIBBONS) {
            for (let i = 0; i <= COLUMNS; i++) drawColumn(r, i / COLUMNS * 1.3 - 0.15);
        }
        shadeTitle();
    }

    function tick(now) {
        requestAnimationFrame(tick);
        if (now - last < FRAME_MS - 2) return;
        const dt = Math.min(0.1, (now - last) / 1000);
        last = now;
        const ease = (value, target, rate) => value + (target - value) * (1 - Math.exp(-dt * rate));
        speed = ease(speed, SPEED[name] || 1, 3);
        clock += dt * speed;
        open = ease(open, name === 'ok' ? 1 : 0, name === 'ok' ? 5 : 2);
        if (open < 0.004) open = 0;
        refused = ease(refused, name === 'no' ? 1 : 0, 5);
        lift = ease(lift, name === 'busy' ? 0.5 : 0, 3.2);
        draw();
    }

    window.Aurora = {
        state(next) {
            name = next;
            if (!isStill) return;
            open = next === 'ok' ? 1 : 0;
            refused = next === 'no' ? 1 : 0;
            draw();
        },
        digit() { lift = Math.min(1, lift + 0.55); },
    };

    window.addEventListener('resize', resize);
    resize();
    if (!isStill) requestAnimationFrame(tick);
})();
