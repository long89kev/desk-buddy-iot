// Three.js r187 is bundled locally with the MIT license in vendor/three.
import {
  CanvasTexture, CylinderGeometry, DirectionalLight, DoubleSide, Group, HemisphereLight,
  LatheGeometry, Mesh, MeshBasicMaterial, MeshStandardMaterial, OrthographicCamera,
  PCFShadowMap, PlaneGeometry, Raycaster, RoundedBoxGeometry, Scene, SphereGeometry,
  SRGBColorSpace, TorusGeometry, Vector2, Vector3, WebGLRenderer
} from './vendor/three/three-r187.js';

const UP = new Vector3(0, 1, 0);
const ORIGIN = new Vector3(0, 1.34, .11);
const MIN_YAW = -.66;
const MAX_YAW = .72;

function material(color, options = {}) {
  return new MeshStandardMaterial({ color, roughness: .81, ...options });
}

function mesh(parent, geometry, surface, x, y, z) {
  const object = new Mesh(geometry, surface);
  object.position.set(x, y, z);
  object.castShadow = true;
  object.receiveShadow = true;
  parent.add(object);
  return object;
}

function rounded(parent, surface, size, center, radius = .045) {
  return mesh(parent, new RoundedBoxGeometry(...size, 3, radius), surface, ...center);
}

function tube(parent, surface, from, to, radius, endRadius = radius) {
  const start = new Vector3(...from);
  const end = new Vector3(...to);
  const direction = end.clone().sub(start);
  const middle = start.addScaledVector(direction, .5);
  const object = mesh(parent, new CylinderGeometry(endRadius, radius, direction.length(), 20),
    surface, middle.x, middle.y, middle.z);
  object.quaternion.setFromUnitVectors(UP, direction.normalize());
  return object;
}

function glowTexture(inner, middle, outer) {
  const image = document.createElement('canvas');
  image.width = image.height = 128;
  const ctx = image.getContext('2d');
  const gradient = ctx.createRadialGradient(64, 64, 7, 64, 64, 64);
  gradient.addColorStop(0, inner);
  gradient.addColorStop(.52, middle);
  gradient.addColorStop(1, outer);
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, 128, 128);
  const texture = new CanvasTexture(image);
  texture.colorSpace = SRGBColorSpace;
  return texture;
}

function glow(parent, surface, size, center) {
  const object = new Mesh(new PlaneGeometry(...size), surface);
  object.rotation.x = -Math.PI / 2;
  object.position.set(...center);
  parent.add(object);
  return object;
}

function createFurniture(scene) {
  const oak = material('#d6aa7d');
  const sage = material('#608671');
  const cream = material('#dbd4bb');
  const mat = material('#99b4a6');
  const dark = material('#314941');
  const clay = material('#bd7c63');
  const paper = material('#e9dbc0');
  const floor = material('#c1d2ba');
  const contact = new MeshBasicMaterial({
    map: glowTexture('#2b493a44', '#2b493a26', '#2b493a00'), transparent: true, depthWrite: false
  });
  glow(scene, contact, [9.2, 6.0], [.25, -.16, .12]);
  rounded(scene, floor, [6.8, .18, 4.35], [0, -.09, .20], .09);

  rounded(scene, oak, [5.15, .24, 2.54], [0, 1.40, -.01], .115);
  rounded(scene, sage, [4.19, .19, .10], [0, 1.19, -.93]);
  for (const x of [-1, 1]) {
    for (const z of [-1, 1]) {
      tube(scene, sage, [x*2.20, 0, z*1.01], [x*2.01, 1.33, z*.86], .074, .108);
    }
    rounded(scene, sage, [.105, .095, 1.69], [x*2.11, .28, -.02]);
  }

  rounded(scene, mat, [2.42, .035, 1.09], [.05, 1.54, .45], .017);
  rounded(scene, dark, [1.24, .065, .82], [-.13, 1.583, .21], .03);
  rounded(scene, material('#547665'), [1.05, .015, .26], [-.13, 1.619, .16], .006);
  rounded(scene, mat, [.33, .013, .15], [-.13, 1.622, .39], .005);
  const laptop = new Group();
  laptop.position.set(-.13, 1.60, -.16);
  laptop.rotation.x = -.14;
  scene.add(laptop);
  rounded(laptop, dark, [1.24, .78, .075], [0, .36, 0], .036);
  rounded(laptop, material('#89aaa0', { roughness: .40, emissive: '#304d42', emissiveIntensity: .20 }),
    [1.11, .65, .025], [0, .36, .04], .012);
  const screenInk = new MeshBasicMaterial({ color: '#d6e6cf' });
  rounded(laptop, screenInk, [.38, .022, .013], [-.25, .49, .056], .006).castShadow = false;
  rounded(laptop, screenInk, [.27, .014, .013], [-.31, .42, .056], .006).castShadow = false;

  const book = new Group();
  book.position.set(.93, 1.57, .65);
  book.rotation.y = -.18;
  scene.add(book);
  rounded(book, clay, [.59, .095, .45], [0, 0, 0], .027);
  rounded(book, paper, [.55, .058, .42], [.019, 0, .018], .021);
  rounded(book, clay, [.59, .019, .45], [0, .043, 0], .008);
  const pencil = rounded(scene, material('#b08855'), [.32, .035, .039], [.94, 1.641, .73], .016);
  pencil.rotation.y = -.58;

  const plant = new Group();
  plant.position.set(-.86, 1.521, -.71);
  scene.add(plant);
  const pot = [
    [0, 0], [.154, 0], [.173, .035], [.216, .266], [.210, .283], [.189, .283], [.181, .244]
  ].map(([r, y]) => new Vector2(r, y));
  mesh(plant, new LatheGeometry(pot, 32), clay, 0, 0, 0);
  tube(plant, material('#58463b'), [0, .24, 0], [0, .249, 0], .185);
  const leafColors = [material('#789a66'), material('#99ad74'), material('#688a60')];
  const leafGeometry = new SphereGeometry(1, 12, 8);
  for (const [i, [x, y, z]] of [
    [-.27,.39,.07], [-.16,.54,-.06], [.04,.67,.02], [.22,.49,-.08],
    [.28,.40,.12], [-.02,.48,.18]
  ].entries()) {
    const leaf = mesh(plant, leafGeometry, leafColors[i % leafColors.length], x, y, z);
    leaf.scale.set(.086, .169, .033);
    leaf.rotation.z = -x * 3.7;
    leaf.rotation.x = z * 3.7;
  }

  const chair = new Group();
  chair.position.set(-.32, 0, 1.53);
  chair.rotation.y = -.12;
  scene.add(chair);
  rounded(chair, cream, [1.22, .18, .79], [0, .62, 0], .085);
  rounded(chair, sage, [1.22, .31, .12], [0, 1.15, .33], .058);
  for (const x of [-1, 1]) {
    tube(chair, sage, [x*.54, 0, -.37], [x*.46, .62, -.28], .048, .062);
    tube(chair, sage, [x*.53, 0, .38], [x*.47, 1.15, .33], .049, .066);
  }
}

function createLamp(scene) {
  const lamp = new Group();
  lamp.position.set(-1.88, 1.52, -.56);
  scene.add(lamp);
  const shell = material('#6b9880', { roughness: .53 });
  const frame = material('#467661');
  const hinge = material('#bc9e69');
  const base = [
    [0, 0], [.27, 0], [.304, .014], [.322, .047], [.315, .077], [.279, .108], [0, .108]
  ].map(([r, y]) => new Vector2(r, y));
  mesh(lamp, new LatheGeometry(base, 36), shell, 0, 0, 0);
  tube(lamp, frame, [0,.08,0], [-.22,.63,-.07], .043);
  tube(lamp, frame, [-.22,.63,-.07], [.105,1.03,-.06], .042);
  mesh(lamp, new SphereGeometry(.065, 16, 10), hinge, -.22,.63,-.07);

  const head = new Group();
  head.position.set(.17, .91, -.015);
  head.rotation.z = .25;
  head.rotation.x = -.15;
  lamp.add(head);
  const cover = [
    [.287,0], [.317,.025], [.309,.066], [.259,.192], [.214,.255],
    [.141,.295], [.064,.306], [0,.306]
  ].map(([r, y]) => new Vector2(r, y));
  mesh(head, new LatheGeometry(cover, 40), shell, 0, 0, 0);
  const bulb = material('#b8bfb0', { emissive: '#ffd17b', emissiveIntensity: 0 });
  const diffuser = mesh(head, new SphereGeometry(.27, 24, 16), bulb, 0, .019, 0);
  diffuser.scale.y = .14;
  diffuser.castShadow = false;

  const pool = glow(scene, new MeshBasicMaterial({
    map: glowTexture('#fff2c3d0', '#ffdd855e', '#ffdb8000'), transparent: true, depthWrite: false
  }), [1.66, 1.14], [-1.54, 1.525, -.30]);
  pool.visible = false;
  return {
    setPower(on) {
      bulb.color.set(on ? '#ffe7a1' : '#b8bfb0');
      bulb.emissiveIntensity = on ? .74 : 0;
      pool.visible = on;
    }
  };
}

function createFan(scene) {
  const fan = new Group();
  fan.position.set(1.62, 1.52, -.55);
  scene.add(fan);
  const shell = material('#dedbc1');
  const guard = material('#eee8cd', { roughness: .53 });
  const louver = material('#779585');
  const lower = rounded(fan, shell, [.70, .13, .53], [0, .065, .01], .064);
  lower.rotation.y = -.08;
  tube(fan, shell, [0,.11,0], [0,.62,0], .084);
  tube(fan, louver, [0,.72,-.165], [0,.72,-.08], .43, .46);
  const bladeGroup = new Group();
  bladeGroup.position.set(0, .72, -.015);
  fan.add(bladeGroup);
  const blades = material('#a8bda3', { roughness: .67 });
  const bladeGeometry = new RoundedBoxGeometry(.135, .265, .068, 2, .033);
  for (let i = 0; i < 4; i++) {
    const angle = i * Math.PI / 2;
    const blade = mesh(bladeGroup, bladeGeometry, blades, -Math.sin(angle)*.22, Math.cos(angle)*.22, 0);
    blade.rotation.z = angle + .43;
    blade.castShadow = false;
  }
  for (const radius of [.24, .35, .466]) {
    mesh(fan, new TorusGeometry(radius, radius > .4 ? .029 : .010, 8, 64), guard, 0,.72,.055);
  }
  for (let i = 0; i < 16; i++) {
    const angle = i*Math.PI/8;
    const wire = tube(fan, guard, [Math.cos(angle)*.108, .72+Math.sin(angle)*.108,.075],
      [Math.cos(angle)*.463, .72+Math.sin(angle)*.463,.053], .007);
    wire.castShadow = false;
  }
  tube(fan, shell, [0,.72,.05], [0,.72,.107], .105, .096);
  const indicator = material('#748778', { emissive: '#96dd96', emissiveIntensity: 0 });
  tube(fan, indicator, [0,.72,.108], [0,.72,.117], .033);
  return {
    setPower(on) {
      indicator.color.set(on ? '#94cda5' : '#748778');
      indicator.emissiveIntensity = on ? .55 : 0;
    },
    rotate(delta) { bladeGroup.rotation.z -= delta * 9; }
  };
}

export function createDeskScene(stage, toggleRelay) {
  const canvas = stage.querySelector('canvas');
  const controls = stage.querySelector('.desk-view-controls');
  const fallback = stage.querySelector('.desk-fallback');
  const hint = stage.closest('.desk-experience').querySelector('.desk-tap-hint');
  const [left, right] = controls.querySelectorAll('button');
  const renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  renderer.shadowMap.needsUpdate = true;

  const scene = new Scene();
  const camera = new OrthographicCamera(-4, 4, 3, -3, .1, 40);
  const key = new DirectionalLight('#fff0d2', 2.25);
  key.position.set(-3, 7.8, 4.5);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.camera.left = key.shadow.camera.bottom = -5;
  key.shadow.camera.right = key.shadow.camera.top = 5;
  key.shadow.camera.far = 18;
  key.shadow.normalBias = .029;
  key.shadow.radius = 3;
  key.shadow.intensity = .54;
  scene.add(key, new HemisphereLight('#f3f8eb', '#a7ac95', 2.25));
  createFurniture(scene);
  const lamp = createLamp(scene);
  const fan = createFan(scene);

  // Larger raycast targets make the model itself usable with a fingertip.
  const raycaster = new Raycaster();
  const pointer = new Vector2();
  const touchSurface = new MeshBasicMaterial({ side: DoubleSide });
  const targets = [
    [1, [-1.73, 2.37, -.53], [.53, .62, .42]],
    [1, [-1.88, 1.67, -.56], [.40, .18, .40]],
    [2, [1.62, 2.15, -.54], [.67, .64, .37]],
    [2, [1.62, 1.65, -.54], [.43, .16, .34]]
  ].map(([channel, center, radius]) => {
    const target = new Mesh(new SphereGeometry(1, 16, 12), touchSurface);
    target.position.set(...center);
    target.scale.set(...radius);
    target.updateMatrixWorld(true);
    target.userData.channel = channel;
    return target;
  });

  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  let relays = {};
  let yaw = .36;
  let frame = 0;
  let previousTime = 0;
  let visible = true;
  let available = true;
  let drag = null;

  function animateFan() {
    return relays[2]?.value === true && relays[2]?.online && !reducedMotion.matches;
  }

  function render(time) {
    frame = 0;
    if (!available || !visible || document.hidden) return;
    if (animateFan() && previousTime) fan.rotate(Math.min((time - previousTime) / 1000, .05));
    previousTime = time;
    renderer.render(scene, camera);
    if (animateFan()) schedule();
  }

  function schedule() {
    if (!frame && available && visible && !document.hidden) frame = requestAnimationFrame(render);
  }

  function setYaw(angle) {
    yaw = Math.max(MIN_YAW, Math.min(MAX_YAW, angle));
    camera.position.set(Math.sin(yaw)*8.5, 5.72, Math.cos(yaw)*8.5);
    camera.lookAt(ORIGIN);
    camera.updateMatrixWorld();
    left.disabled = yaw <= MIN_YAW;
    right.disabled = yaw >= MAX_YAW;
    schedule();
  }

  function fit() {
    const { clientWidth: width, clientHeight: height } = stage;
    if (!width || !height) return;
    const aspect = width / height;
    const span = Math.max(4.79, 8.18 / aspect);
    camera.left = -span * aspect / 2;
    camera.right = -camera.left;
    camera.top = span * .47;
    camera.bottom = -span * .53;
    camera.updateProjectionMatrix();
    renderer.setSize(width, height, false);
    schedule();
  }

  function channelAt(event) {
    const bounds = canvas.getBoundingClientRect();
    pointer.set((event.clientX - bounds.left) / bounds.width * 2 - 1,
      -(event.clientY - bounds.top) / bounds.height * 2 + 1);
    raycaster.setFromCamera(pointer, camera);
    return raycaster.intersectObjects(targets, false)[0]?.object.userData.channel;
  }

  function setAvailability(next) {
    available = next;
    stage.classList.toggle('is-interactive', next);
    controls.hidden = hint.hidden = !next;
    fallback.hidden = next;
  }

  canvas.addEventListener('pointerdown', event => {
    if (drag || event.button !== 0 || !available) return;
    drag = { id: event.pointerId, x: event.clientX, y: event.clientY, yaw, rotating: false };
    canvas.setPointerCapture(event.pointerId);
  });
  canvas.addEventListener('pointermove', event => {
    if (!drag) {
      const state = relays[channelAt(event)];
      canvas.toggleAttribute('data-target', Boolean(state?.online && !state.pending));
      return;
    }
    if (drag.id !== event.pointerId) return;
    const dx = event.clientX - drag.x;
    const dy = event.clientY - drag.y;
    if (!drag.rotating && Math.abs(dx) > Math.max(8, Math.abs(dy))) {
      drag.rotating = true;
      canvas.setAttribute('data-dragging', '');
    }
    if (drag.rotating) setYaw(drag.yaw - dx * .007);
  });
  function finishPointer(event) {
    if (drag?.id !== event.pointerId) return;
    const tap = event.type === 'pointerup' && !drag.rotating &&
      Math.hypot(event.clientX - drag.x, event.clientY - drag.y) <= 8;
    drag = null;
    canvas.removeAttribute('data-dragging');
    if (tap) {
      const channel = channelAt(event);
      if (channel) toggleRelay(channel);
    }
  }
  for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) {
    canvas.addEventListener(type, finishPointer);
  }
  canvas.addEventListener('pointerleave', () => canvas.removeAttribute('data-target'));
  canvas.addEventListener('webglcontextlost', event => {
    event.preventDefault();
    setAvailability(false);
  });
  canvas.addEventListener('webglcontextrestored', () => {
    renderer.shadowMap.needsUpdate = true;
    setAvailability(true);
    fit();
  });
  left.addEventListener('click', () => setYaw(yaw - .24));
  right.addEventListener('click', () => setYaw(yaw + .24));
  new ResizeObserver(fit).observe(stage);
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    previousTime = 0;
    if (visible) schedule();
  }).observe(stage);
  reducedMotion.addEventListener('change', schedule);
  document.addEventListener('visibilitychange', () => { previousTime = 0; schedule(); });
  setYaw(yaw);
  fit();
  setAvailability(true);

  return {
    setRelays(next) {
      const lampChanged = relays[1]?.value !== next[1].value;
      const fanChanged = relays[2]?.value !== next[2].value || relays[2]?.online !== next[2].online;
      relays = next;
      if (lampChanged) lamp.setPower(next[1].value === true);
      if (fanChanged) {
        fan.setPower(next[2].value === true);
        previousTime = 0;
      }
      if (lampChanged || fanChanged) schedule();
    }
  };
}
