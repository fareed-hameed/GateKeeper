/*
 * aegis-identity.js — Persistent device identity for AEGIS
 *
 * Strategy:
 *   - Random UUID is the stable device ID (never drifts across browser updates).
 *   - Evercookie persists the UUID across many client-side stores (cookie,
 *     localStorage, sessionStorage, IndexedDB, Web SQL, window.name, userData).
 *   - ThumbmarkJS produces a browser signature used only as a soft audit
 *     field — it is NOT the identity and does NOT gate access, so signature
 *     drift across browser updates cannot lock the user out.
 *
 * Globals exposed:
 *   window.gkFingerprint    — stable UUID string
 *   window.gkSignature      — thumbmark hash (nullable, non-blocking)
 *   window.gkIdentityReady  — Promise<string> resolves to the UUID
 *
 * Back-compat:
 *   Calls window.onFingerprintReady() once window.gkFingerprint is set.
 */
(function () {
    'use strict';

    var KEY = 'aegis_did';

    function uuidv4() {
        if (window.crypto && typeof window.crypto.randomUUID === 'function') {
            return window.crypto.randomUUID();
        }
        var b = new Uint8Array(16);
        (window.crypto || window.msCrypto).getRandomValues(b);
        b[6] = (b[6] & 0x0f) | 0x40;
        b[8] = (b[8] & 0x3f) | 0x80;
        var h = [];
        for (var i = 0; i < 16; i++) {
            h.push(b[i].toString(16).padStart(2, '0'));
        }
        return (
            h.slice(0, 4).join('') + '-' +
            h.slice(4, 6).join('') + '-' +
            h.slice(6, 8).join('') + '-' +
            h.slice(8, 10).join('') + '-' +
            h.slice(10, 16).join('')
        );
    }

    // Keep a stored value only if it is a random UUID; the server refuses others.
    function validId(value) {
        var id = String(value || '').trim().toLowerCase();
        return /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(id) ? id : null;
    }

    function initEvercookie() {
        if (typeof evercookie !== 'function') return null;
        try {
            // Client-side backends only. png, etag and cache are ON by default
            // in evercookie and need PHP files AEGIS does not have: they would
            // store the public "404 Not Found" page as the device ID.
            return new evercookie({
                history: false,
                java: false,
                silverlight: false,
                lso: false,
                pngCookieName: false,
                etagCookieName: false,
                cacheCookieName: false,
                db: true,
                idb: true
            });
        } catch (e) {
            return null;
        }
    }

    function ecGet(ec, key) {
        return new Promise(function (resolve) {
            var done = false;
            var finish = function (v) {
                if (done) return;
                done = true;
                resolve(v || null);
            };
            try {
                ec.get(key, function (value) { finish(value); }, 1); // 1 = do not re-save what was read
            } catch (e) {
                finish(null);
            }
            // On a first visit evercookie keeps polling for about 3 s. A known phone
            // answers in under half a second, so cap the wait: visitors watch it.
            setTimeout(function () { finish(null); }, 1000);
        });
    }

    function ecSet(ec, key, value) {
        try { ec.set(key, value); } catch (e) { /* swallow */ }
    }

    function lsGet(key) {
        try { return localStorage.getItem(key); } catch (e) { return null; }
    }

    function lsSet(key, value) {
        try { localStorage.setItem(key, value); } catch (e) { /* swallow */ }
    }

    function cookieGet(key) {
        try {
            var m = document.cookie.match(new RegExp('(?:^|; )' + key + '=([^;]*)'));
            return m ? decodeURIComponent(m[1]) : null;
        } catch (e) { return null; }
    }

    function cookieSet(key, value) {
        try {
            // ~10 years, scoped to site, Lax to survive normal top-level nav.
            var maxAge = 60 * 60 * 24 * 365 * 10;
            document.cookie =
                key + '=' + encodeURIComponent(value) +
                '; path=/; max-age=' + maxAge + '; SameSite=Lax' +
                (location.protocol === 'https:' ? '; Secure' : '');
        } catch (e) { /* swallow */ }
    }

    async function computeSignature() {
        try {
            if (typeof ThumbmarkJS === 'undefined') return null;
            var tm = new ThumbmarkJS.Thumbmark();
            var res = await tm.get();
            if (!res) return null;
            return res.thumbmark || res.hash || null;
        } catch (e) {
            return null;
        }
    }

    window.gkFingerprint = null;
    window.gkSignature = null;

    window.gkIdentityReady = (async function () {
        var ec = initEvercookie();

        // 1. Look for an existing UUID in any available store.
        var did = null;
        if (ec) did = validId(await ecGet(ec, KEY));
        if (!did) did = validId(lsGet(KEY));
        if (!did) did = validId(cookieGet(KEY));

        // 2. Generate if absent.
        if (!did) {
            did = uuidv4();
        }

        // 3. Write back to every store so any cleared backend is re-seeded.
        if (ec) ecSet(ec, KEY, did);
        lsSet(KEY, did);
        cookieSet(KEY, did);

        window.gkFingerprint = did;

        // 4. Fire the back-compat callback for existing templates.
        if (typeof window.onFingerprintReady === 'function') {
            try { window.onFingerprintReady(); } catch (e) { /* swallow */ }
        }

        // 5. Compute signature in the background — never gates readiness.
        computeSignature().then(function (sig) { window.gkSignature = sig; });

        return did;
    })();
})();
