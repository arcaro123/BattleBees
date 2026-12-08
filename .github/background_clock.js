/* Pygbag normally yields through requestAnimationFrame. Native rAF is
 * suspended for hidden tabs. Use a normal timer while hidden, rescheduling
 * pending callbacks on visibility changes. Browser throttling still applies.
 * No audio, permission tricks, or attempts to defeat the page lifecycle.
 */
(function () {
    "use strict";
    const nativeRAF = window.requestAnimationFrame.bind(window);
    const nativeCancel = window.cancelAnimationFrame.bind(window);
    let next = 1;
    const pending = new Map();
    const status = { epoch: document.hidden ? 1 : 0 };
    window.beeBackground = status;
    function disarm(entry) {
        if (entry.timer) window.clearTimeout(entry.handle);
        else nativeCancel(entry.handle);
    }
    function arm(id, entry) {
        entry.timer = document.hidden;
        const generation = ++entry.generation;
        const fire = (stamp) => {
            if (pending.get(id) !== entry || entry.generation !== generation) return;
            pending.delete(id);
            entry.callback(stamp);
        };
        entry.handle = entry.timer
            ? window.setTimeout(() => fire(window.performance.now()), 250)
            : nativeRAF(fire);
    }
    window.requestAnimationFrame = function (callback) {
        if (typeof callback !== "function") throw new TypeError("Expected callback");
        const id = next++;
        const entry = { callback, timer: false, handle: 0, generation: 0 };
        pending.set(id, entry);
        arm(id, entry);
        return id;
    };
    window.cancelAnimationFrame = function (id) {
        const entry = pending.get(id);
        if (!entry) return;
        pending.delete(id);
        disarm(entry);
    };
    document.addEventListener("visibilitychange", () => {
        if (document.hidden) status.epoch++;
        for (const [id, entry] of pending) {
            disarm(entry);
            arm(id, entry);
        }
    });
}());
