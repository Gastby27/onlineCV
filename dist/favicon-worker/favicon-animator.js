const defaults = {
  images: [],       // 0 = use emoji, 1 = apply effect, 2+ = frame sequence
  emoji: "⚙️",
  effect: "spin",   // spin | pulse | bounce | blink
  speed: 12,        // frames per second
  frameCount: 24,   // frames per loop (ignored for sequences)
  delay: 0,         // ms before the first frame
  pause: 0,         // ms between loops
  loops: 0,         // 0 = infinite
  reverse: false,
  size: 64,         // px
};

export function createFaviconAnimator(userOptions = {}) {
  let options = { ...defaults, ...userOptions };
  let worker = null;
  const originals = [...document.querySelectorAll('link[rel~="icon"]')];
  const link = document.createElement("link");
  link.rel = "icon";

  function halt() {
    worker?.terminate();
    worker = null;
  }

  function start() {
    halt();
    worker = new Worker(new URL("./favicon-worker.js", import.meta.url));
    worker.onmessage = ({ data }) => {
      if (data.error) console.error(data.error);
      if (data.error || data.done) return halt();
      originals.forEach((original) => original.remove());
      link.href = data.frame;
      if (!link.isConnected) document.head.append(link);
    };
    // Resolve image paths against the page, not the worker script
    const images = options.images.map((src) => new URL(src, document.baseURI).href);
    worker.postMessage({ ...options, images });
  }

  function stop() {
    halt();
    link.remove();
    document.head.append(...originals);
  }

  function update(changes) {
    options = { ...options, ...changes };
    start();
  }

  return { start, stop, pause: halt, update };
}