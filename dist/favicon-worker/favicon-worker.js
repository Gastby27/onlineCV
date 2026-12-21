// Renders all frames once, then emits them on a timer.
const effects = {
  spin: (ctx, t) => ctx.rotate(2 * Math.PI * t),
  pulse: (ctx, t) => {
    const scale = 1 - 0.35 * Math.sin(Math.PI * t);
    ctx.scale(scale, scale);
  },
  bounce: (ctx, t, size) => {
    ctx.translate(0, size * (0.1 - 0.2 * Math.sin(Math.PI * t)));
    ctx.scale(0.8, 0.8);
  },
  blink: (ctx, t) => {
    ctx.globalAlpha = t < 0.5 ? 1 : 0.2;
  },
};

async function loadBitmap(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Cannot load ${url}: ${response.status}`);
  return createImageBitmap(await response.blob());
}

function drawSource(ctx, bitmap, emoji, size) {
  if (bitmap) {
    ctx.drawImage(bitmap, -size / 2, -size / 2, size, size);
    return;
  }
  ctx.font = `${size * 0.8}px sans-serif`;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(emoji, 0, size * 0.05);
}

async function renderFrames({ images, emoji, effect, frameCount, size }) {
  const bitmaps = await Promise.all(images.map(loadBitmap));
  const isSequence = bitmaps.length > 1;
  const total = isSequence ? bitmaps.length : frameCount;
  const canvas = new OffscreenCanvas(size, size);
  const ctx = canvas.getContext("2d");
  const reader = new FileReaderSync();
  const frames = [];

  for (let i = 0; i < total; i++) {
    ctx.save();
    ctx.clearRect(0, 0, size, size);
    ctx.translate(size / 2, size / 2);
    if (!isSequence) effects[effect]?.(ctx, i / total, size);
    drawSource(ctx, isSequence ? bitmaps[i] : bitmaps[0], emoji, size);
    ctx.restore();
    frames.push(reader.readAsDataURL(await canvas.convertToBlob()));
  }
  return frames;
}

function play(frames, { speed, delay, pause, loops }) {
  const interval = 1000 / speed;
  let index = 0;
  let completed = 0;

  function tick() {
    if (index < frames.length) {
      postMessage({ frame: frames[index++] });
      setTimeout(tick, interval);
      return;
    }
    index = 0;
    completed++;
    const isDone = loops > 0 && completed >= loops;
    if (isDone || pause > 0) postMessage({ frame: frames[0] });
    if (isDone) postMessage({ done: true });
    else setTimeout(tick, pause);
  }

  setTimeout(tick, delay);
}

onmessage = async ({ data: options }) => {
  try {
    const frames = await renderFrames(options);
    if (options.reverse) frames.reverse();
    play(frames, options);
  } catch (error) {
    postMessage({ error: error.message });
  }
};