const deck = document.querySelector('.cur8-cards');
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');

const navigation = document.querySelector('#cur8-navigation');
const menuToggle = document.querySelector('.cur8-menu-toggle');

menuToggle.addEventListener('click', () => {
  navigation.showModal();
  menuToggle.setAttribute('aria-expanded', 'true');
});
navigation.addEventListener('close', () => menuToggle.setAttribute('aria-expanded', 'false'));
navigation.addEventListener('click', (event) => {
  if (event.target.closest('.cur8-menu-close, a')) {
    navigation.close();
  } else if (event.target === navigation) {
    const rect = navigation.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right ||
        event.clientY < rect.top || event.clientY > rect.bottom) navigation.close();
  }
});

const trees = [...deck.querySelectorAll('.cur8-culture-graph')];
const gemRise = deck.querySelector('.cur8-gem-rise');
const initialGemAngle = .34;
let gemAngle = initialGemAngle;
const treeMotion = new Map(trees.map((tree) => {
  const overlays = [...tree.querySelectorAll('.cur8-tree-ripple [data-tree-edge]')];
  const branches = [...tree.querySelectorAll('.cur8-tree-branches [data-tree-edge]')].map((path, index) => ({
    paths: [path, overlays[index]],
    endpoints: path.dataset.treeEdge.split(' ').map(Number),
  }));
  return [tree, {
    branches,
    labels: [...tree.querySelectorAll('[data-tree-position]')].map((label) => ({
      element: label,
      origin: label.dataset.treePosition.split(' ').map(Number),
      halfWidth: label.querySelector('text').textContent.length * 2.9,
    })),
    visible: false,
    time: 0,
    amplitude: tree.classList.contains('cur8-culture-graph--mobile') ? 17 : 29,
  }];
}));
let treeFrame;
let lastTreeFrame;

function rippleTree(tree) {
  if (!reducedMotion.matches) tree.classList.add('is-rippling');
}

function positionTree(tree, state) {
  const { labels, branches, amplitude, time } = state;
  const treeBounds = tree.getBoundingClientRect();
  if (!treeBounds.width) return;
  const gemBounds = gemRise.getBoundingClientRect();
  const treeWidth = tree.viewBox.baseVal.width;
  const scale = treeWidth / treeBounds.width;
  const centerX = (gemBounds.left + gemBounds.width / 2 - treeBounds.left) * scale;
  const centerY = (gemBounds.top + gemBounds.height / 2 - treeBounds.top) * scale;
  const radiusX = gemBounds.width * scale * (.16 + .29 * Math.abs(Math.cos(gemAngle)));
  const radiusY = Math.max(1, gemBounds.height * scale * .44);
  const phase = time * Math.PI * 2 / 4900;
  const moving = !reducedMotion.matches;
  const gemPresent = gemRise.parentElement.classList.contains('is-lifting') || !moving;

  const positions = labels.map(({ element, origin: [x, y], halfWidth }, index) => {
    const vertical = (y - 10 - centerY) / (radiusY + 12);
    const direction = x < centerX ? -1 : 1;
    const clearance = radiusX * Math.sqrt(Math.max(0, 1 - vertical * vertical));
    const intrusion = clearance + halfWidth + 5 - Math.abs(x - centerX);
    const shift = index && gemPresent && Math.abs(vertical) < 1 ? Math.max(0, intrusion) : 0;
    const orbit = index && gemPresent && moving ? Math.max(0, 1 - Math.hypot(
      (x - centerX) / (radiusX + 115), (y - 10 - centerY) / (radiusY + 70),
    )) : 0;
    const angle = gemAngle + index * .38;
    const drift = orbit * 16 * (.55 + .45 * Math.cos(angle));
    const labelX = Math.min(treeWidth - halfWidth - 3, Math.max(halfWidth + 3, x + direction * (shift + drift)));
    const labelY = y + (moving ? (orbit * 11 + Math.min(shift * .15, 3)) * Math.sin(angle) : 0);
    element.setAttribute('transform', `translate(${labelX.toFixed(1)} ${labelY.toFixed(1)})`);
    return [labelX, labelY];
  });
  branches.forEach(({ paths, endpoints: [parent, child] }, index) => {
    const [x1, y1] = positions[parent];
    const [x2, y2] = positions[child];
    const midY = (y1 + y2) / 2;
    const bend = moving ? amplitude * Math.sin(phase - index * .58) : 0;
    const rise = moving ? amplitude * .23 * Math.sin(phase - index * .58 + .8) : 0;
    const curve = `M${x1.toFixed(1)},${y1.toFixed(1)} C${(x1 + bend).toFixed(1)},${(midY - rise).toFixed(1)} ${(x2 - bend * .65).toFixed(1)},${(midY + rise).toFixed(1)} ${x2.toFixed(1)},${y2.toFixed(1)}`;
    paths.forEach((path) => path.setAttribute('d', curve));
  });
}

function driftBranches(now) {
  if (lastTreeFrame === undefined || now - lastTreeFrame >= 32) {
    const elapsed = lastTreeFrame === undefined ? 0 : Math.min(now - lastTreeFrame, 60);
    lastTreeFrame = now;
    for (const [tree, state] of treeMotion) {
      if (!state.visible) continue;
      state.time += elapsed;
      positionTree(tree, state);
    }
  }
  treeFrame = requestAnimationFrame(driftBranches);
}

function updateTreeMotion() {
  cancelAnimationFrame(treeFrame);
  lastTreeFrame = undefined;
  if (document.hidden) return;
  if (reducedMotion.matches) {
    for (const [tree, state] of treeMotion) if (state.visible) positionTree(tree, state);
  } else if ([...treeMotion.values()].some((state) => state.visible)) {
    treeFrame = requestAnimationFrame(driftBranches);
  }
}

const treeVisibility = new IntersectionObserver((entries) => {
  for (const entry of entries) {
    const state = treeMotion.get(entry.target);
    if (entry.isIntersecting && !state.visible) rippleTree(entry.target);
    state.visible = entry.isIntersecting;
  }
  updateTreeMotion();
}, { threshold: .15 });

for (const tree of trees) {
  treeVisibility.observe(tree);
  tree.addEventListener('pointerenter', (event) => {
    if (event.pointerType === 'mouse' || event.pointerType === 'pen') rippleTree(tree);
  });
  tree.addEventListener('animationend', (event) => {
    if (event.animationName === 'cur8-branch-sway') tree.classList.remove('is-rippling');
  });
}
document.addEventListener('visibilitychange', updateTreeMotion);
window.addEventListener('resize', updateTreeMotion);
reducedMotion.addEventListener('change', () => {
  if (reducedMotion.matches) {
    trees.forEach((tree) => tree.classList.remove('is-rippling'));
  }
  updateTreeMotion();
});

const phoneScene = deck.querySelector('.cur8-phone-scene');
phoneScene.classList.add('is-queued');
const phoneVisibility = new IntersectionObserver(([entry]) => {
  phoneScene.classList.toggle('is-offscreen', !entry.isIntersecting);
  if (entry.isIntersecting) phoneScene.classList.replace('is-queued', 'is-lifting');
}, { threshold: .27 });
phoneVisibility.observe(phoneScene);

const phoneOpen = phoneScene.querySelector('.cur8-phone-open');
const exploreDialog = document.querySelector('#cur8-explore-dialog');
phoneOpen.hidden = false;
phoneOpen.addEventListener('click', () => exploreDialog.showModal());
exploreDialog.querySelector('button').addEventListener('click', () => exploreDialog.close());

const gemCanvas = phoneScene.querySelector('.cur8-gem-mesh');
const gemContext = gemCanvas.getContext('2d');
const gemOutline = phoneScene.querySelector('#cur8-logo-diamond');
const contour = [];
const meshFaces = [];

function buildGemMesh() {
  const segmentCount = 32;
  const circumference = gemOutline.getTotalLength();
  for (let index = 0; index < segmentCount; index++) {
    const point = gemOutline.getPointAtLength(circumference * index / segmentCount);
    contour.push([(point.x - 63) * 10, (point.y - 41) * 10]);
  }
  const ring = (scale, z) => contour.map(([x, y]) => [x * scale, y * scale, z]);
  const rings = [ring(.79, 22), ring(1, 12), ring(1, -12), ring(.79, -22)];
  meshFaces.push({ vertices: rings[0], normal: [0, 0, 1], cap: true });
  meshFaces.push({ vertices: rings[3], normal: [0, 0, -1], cap: true });
  for (let level = 0; level < rings.length - 1; level++) {
    const top = rings[level];
    const bottom = rings[level + 1];
    for (let index = 0; index < segmentCount; index++) {
      const next = (index + 1) % segmentCount;
      const dx = contour[next][0] - contour[index][0];
      const dy = contour[next][1] - contour[index][1];
      const length = Math.hypot(dx, dy);
      meshFaces.push({
        vertices: [top[index], top[next], bottom[next], bottom[index]],
        normal: [dy / length, -dx / length, level === 0 ? .82 : level === 2 ? -.82 : 0],
        cap: false,
      });
    }
  }
}

function renderGem(angle) {
  const tilt = -.14;
  const yawCos = Math.cos(angle), yawSin = Math.sin(angle);
  const tiltCos = Math.cos(tilt), tiltSin = Math.sin(tilt);
  const rotate = ([x, y, z]) => {
    const depth = -x * yawSin + z * yawCos;
    return [x * yawCos + z * yawSin, y * tiltCos - depth * tiltSin, depth * tiltCos + y * tiltSin];
  };
  const visible = meshFaces.flatMap(({ vertices, normal, cap }) => {
    const [nx, ny, nz] = rotate(normal);
    const rear = nz <= 0;
    const points = vertices.map(rotate);
    const depth = points.reduce((sum, point) => sum + point[2], 0) / points.length;
    const length = Math.hypot(nx, ny, nz);
    const light = Math.max(0, (-nx * .38 - ny * .52 + nz * .75) / length);
    const highlight = Math.max(0, (nx * .28 - ny * .24 + nz * .93) / length) ** 14;
    return [{ points, depth, light, highlight, cap, rear }];
  }).sort((a, b) => a.depth - b.depth);

  gemContext.setTransform(2, 0, 0, 2, 0, 0);
  gemContext.clearRect(0, 0, 200, 200);
  const gold = (value, alpha) => `hsl(44 92% ${Math.max(14, Math.min(97, value))}% / ${alpha})`;
  for (const { points, light, highlight, cap, rear } of visible) {
    const base = 37 + light * 35;
    const reflection = 47 * Math.sin(angle + .25);
    const transmission = rear ? .18 : cap ? .43 : .68;
    const rim = rear ? .18 : cap ? .34 : .74;
    const gradient = gemContext.createLinearGradient(32 + reflection, 21, 166 + reflection, 170);
    gradient.addColorStop(0, gold(base + 22, rim));
    gradient.addColorStop(.27, gold(base - 3, transmission));
    gradient.addColorStop(.43, gold(base + 7, transmission * .66));
    gradient.addColorStop(.49, gold(base + 24 + highlight * 23, rear ? .24 : .9));
    gradient.addColorStop(.535, gold(base + 12, transmission));
    gradient.addColorStop(.72, `hsl(51 86% ${base + 6}% / ${transmission * .62})`);
    gradient.addColorStop(1, gold(base - 12, rim));

    gemContext.beginPath();
    points.forEach(([x, y, z], index) => {
      const perspective = 440 / (440 - z);
      const point = [100 + x * perspective, 100 + y * perspective];
      if (index === 0) gemContext.moveTo(...point);
      else gemContext.lineTo(...point);
    });
    gemContext.closePath();
    gemContext.fillStyle = gradient;
    gemContext.strokeStyle = cap && !rear ? gold(base + 29, .66) : gradient;
    gemContext.lineWidth = cap ? .95 : .36;
    gemContext.stroke();
    gemContext.fill();
  }
}

let gemFrame;
let gemTime = 0;
let lastGemFrame;
let sceneInView = false;

function animateGem(time) {
  if (lastGemFrame === undefined || time - lastGemFrame >= 30) {
    if (lastGemFrame !== undefined) gemTime += Math.min(time - lastGemFrame, 55);
    lastGemFrame = time;
    gemAngle = initialGemAngle + gemTime * Math.PI * 2 / 8000;
    renderGem(gemAngle);
  }
  gemFrame = requestAnimationFrame(animateGem);
}

function updateGemAnimation() {
  cancelAnimationFrame(gemFrame);
  lastGemFrame = undefined;
  if (sceneInView && !document.hidden && !reducedMotion.matches) {
    gemFrame = requestAnimationFrame(animateGem);
  }
}

if (gemContext) {
  buildGemMesh();
  renderGem(initialGemAngle);
  gemCanvas.parentElement.classList.add('has-mesh');
  new IntersectionObserver(([entry]) => {
    sceneInView = entry.isIntersecting;
    updateGemAnimation();
  }, { threshold: .27 }).observe(phoneScene);
  document.addEventListener('visibilitychange', updateGemAnimation);
  reducedMotion.addEventListener('change', updateGemAnimation);
}
