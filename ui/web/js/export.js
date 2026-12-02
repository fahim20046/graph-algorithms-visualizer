// Export the canvas as SVG/PNG (for the report) and the trace as JSON.
// CSS custom properties do not travel with a standalone SVG file, so we copy the
// computed styles of every element inline before serialising.

const STYLE_PROPS = [
  'fill', 'fill-opacity', 'stroke', 'stroke-width', 'stroke-dasharray', 'stroke-linecap',
  'stroke-linejoin', 'stroke-opacity', 'opacity', 'font-family', 'font-size', 'font-weight',
  'paint-order', 'visibility', 'display',
];

export function download(filename, blob) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function downloadText(filename, text, type = 'text/plain') {
  download(filename, new Blob([text], { type }));
}

function standaloneSvg(svg) {
  const viewport = svg.querySelector('.viewport');
  const box = viewport.getBBox();
  const pad = 24;
  const clone = svg.cloneNode(true);
  const originals = svg.querySelectorAll('*');
  const copies = clone.querySelectorAll('*');
  originals.forEach((original, i) => {
    const computed = getComputedStyle(original);
    const style = STYLE_PROPS.map((p) => `${p}:${computed.getPropertyValue(p)}`).join(';');
    copies[i].setAttribute('style', style + ';animation:none;transition:none');
  });
  clone.querySelector('.canvas-bg')?.remove();
  clone.querySelector('.viewport').removeAttribute('transform');
  clone.querySelectorAll('.edge-flow, .edge-hit, .edge-label, .rubber-band').forEach((n) => n.remove());

  const width = Math.ceil(box.width + 2 * pad), height = Math.ceil(box.height + 2 * pad);
  clone.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
  clone.setAttribute('viewBox', `${box.x - pad} ${box.y - pad} ${width} ${height}`);
  clone.setAttribute('width', width);
  clone.setAttribute('height', height);
  clone.removeAttribute('class');
  const bg = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
  bg.setAttribute('x', box.x - pad);
  bg.setAttribute('y', box.y - pad);
  bg.setAttribute('width', width);
  bg.setAttribute('height', height);
  bg.setAttribute('fill', getComputedStyle(document.body).getPropertyValue('--canvas').trim() || '#fff');
  clone.insertBefore(bg, clone.querySelector('.viewport'));
  return { text: new XMLSerializer().serializeToString(clone), width, height };
}

export function exportSvg(svg, name) {
  const { text } = standaloneSvg(svg);
  downloadText(`${name}.svg`, text, 'image/svg+xml');
}

export function exportPng(svg, name) {
  return new Promise((resolve, reject) => {
    const { text, width, height } = standaloneSvg(svg);
    const scale = 2; // crisp in printed reports
    const image = new Image();
    image.onload = () => {
      const canvas = document.createElement('canvas');
      canvas.width = width * scale;
      canvas.height = height * scale;
      const ctx = canvas.getContext('2d');
      ctx.scale(scale, scale);
      ctx.drawImage(image, 0, 0, width, height);
      canvas.toBlob((blob) => { download(`${name}.png`, blob); resolve(); }, 'image/png');
    };
    image.onerror = reject;
    image.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(text);
  });
}

export function exportJson(result, name) {
  downloadText(`${name}-trace.json`, JSON.stringify(result, null, 2), 'application/json');
}
