// A trefoil with a fluted surface. A small, fixed mesh supplies the silhouette.
// The shader draws the finer grooves so they can be filtered at any resolution.
const vertex = `#version 300 es
layout(location=0) in vec2 uv;
uniform vec3 rotation;

out vec3 normal;
out vec3 across;
out float groove;
out float depth;

mat2 rotate(float a) {
  float c=cos(a), s=sin(a);
  return mat2(c,s,-s,c);
}

vec3 curve(float t) {
  float radius=1.0+.39*cos(3.*t);
  return vec3(radius*cos(2.*t),radius*sin(2.*t),.46*sin(3.*t));
}

vec3 surface(float t,float u) {
  vec3 tangent=normalize(curve(t+.001)-curve(t-.001));
  vec3 radial=normalize(cross(tangent,vec3(0,0,1)));
  vec3 up=cross(tangent,radial);
  float a=u+2.74+2.*t+.12*sin(t);
  float radius=.295*(1.+.065*sin(3.*u));
  return curve(t)+radius*(cos(a)*radial+sin(a)*up);
}

vec3 orient(vec3 p) {
  p.yz=rotate(rotation.x)*p.yz;
  p.xz=rotate(rotation.y)*p.xz;
  p.xy=rotate(rotation.z)*p.xy;
  return p;
}

void main() {
  float t=uv.x*6.2831853, u=uv.y*6.2831853;
  vec3 p=orient(surface(t,u));
  vec3 axis=orient(surface(t+.001,u)-surface(t-.001,u));
  across=normalize(orient(surface(t,u+.002)-surface(t,u-.002)));
  normal=normalize(cross(across,axis));
  depth=p.z;
  groove=uv.y*58.;
  gl_Position=vec4(p.x,-p.y,-p.z,1.0)*vec4(.57,.57,.4,1.);
}`;

const fragment = `#version 300 es
precision highp float;
in vec3 normal;
in vec3 across;
in float groove;
in float depth;
out vec4 color;

float strip(vec3 n,vec3 light,float width) {
  float d=dot(n,light);
  return exp(-width*d*d);
}
float studio(vec3 n) {
  float edge=1.-abs(n.z);
  float top=.5-.5*n.y;
  float spot=max(0.,dot(n,vec3(-.55,-.45,.70)));
  return .095+.48*top*top+.62*edge*edge*edge
    +1.15*strip(n,vec3(.9,.28,-.23),27.)
    +2.3*strip(n,vec3(.2,.85,.6),54.)
    +4.8*pow(spot,40.);
}

void main() {
  vec3 n=normalize(normal);
  if(n.z<0.) n=-n;
  float filterWidth=1.-smoothstep(.15,.75,fwidth(groove));
  float a=groove*6.2831853;
  vec3 fluted=normalize(n+.74*sin(a)*normalize(across));
  float shine=mix(studio(n),studio(fluted),.33*filterWidth);
  float occlusion=mix(.77,.28+.72*pow(.5-.5*cos(a),.44),filterWidth);
  float value=.76*shine*exp(1.26*depth)*occlusion;
  vec3 blue=pow(1.-exp(-vec3(.15,.31,1.55)*value),vec3(2.,1.16,1.24));
  color=vec4(blue,1.);
}`;

function buildKnot(gl) {
  const program = gl.createProgram();
  for (const [type, source] of [
    [gl.VERTEX_SHADER, vertex],
    [gl.FRAGMENT_SHADER, fragment],
  ]) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    gl.attachShader(program, shader);
    gl.deleteShader(shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return null;
  gl.useProgram(program);
  const steps = 300,
    sides = 56;
  const vertices = [],
    triangles = [];
  for (let i = 0; i <= steps; i++) {
    for (let j = 0; j <= sides; j++) {
      vertices.push(i / steps, j / sides);
      if (!i || !j) continue;
      const a = i * (sides + 1) + j;
      const b = a - sides - 1;
      triangles.push(b - 1, b, a, a, a - 1, b - 1);
    }
  }
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(vertices), gl.STATIC_DRAW);
  gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  gl.enableVertexAttribArray(0);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(triangles), gl.STATIC_DRAW);
  gl.enable(gl.DEPTH_TEST);
  const rotation = gl.getUniformLocation(program, 'rotation');
  return (x, y) => {
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.uniform3f(rotation, 0.37 + x, -0.41 + y, -1.14);
    gl.drawElements(gl.TRIANGLES, triangles.length, gl.UNSIGNED_SHORT, 0);
  };
}

function sculpture() {
  const canvas = document.querySelector('#knot');
  const motion = document.querySelector('#motion');
  const hero = document.querySelector('.hero');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  if (!('IntersectionObserver' in window) || !('ResizeObserver' in window)) return;
  const gl = canvas.getContext('webgl2', { antialias: true, powerPreference: 'low-power' });
  if (!gl) return;
  // Use a compositor animation for idle motion. Compile and draw the 3D
  // surface only on interaction, including on software-rendered devices.
  let draw,
    frame = 0,
    visible = false;
  let x = 0,
    y = 0,
    targetX = 0,
    targetY = 0,
    drag;
  let paused = reduce.matches;
  let baseX = 0,
    baseY = 0;
  hero.classList.add('interactive');

  function render() {
    frame = 0;
    if (!visible || document.hidden) return;
    if (!draw) draw = buildKnot(gl);
    if (!draw) return fallback();
    const size = Math.min(1280, Math.round(canvas.clientWidth * Math.min(devicePixelRatio, 2)));
    if (canvas.width !== size || canvas.height !== size) {
      canvas.width = canvas.height = size;
      gl.viewport(0, 0, size, size);
    }
    const ease = paused || drag ? 1 : 0.28;
    x += (targetX - x) * ease;
    y += (targetY - y) * ease;
    draw(x, y);
    if (!hero.classList.contains('rendered')) hero.classList.add('rendered');
    if (Math.abs(targetX - x) + Math.abs(targetY - y) > 0.003) requestDraw();
  }
  function requestDraw() {
    if (!frame && visible && !document.hidden) frame = requestAnimationFrame(render);
  }
  function updateMotion() {
    hero.classList.toggle('moving', !paused && visible && !document.hidden);
    motion.setAttribute('aria-label', paused ? 'Play animation' : 'Pause animation');
    motion.classList.toggle('paused', paused);
  }
  function fallback() {
    visible = false;
    canvas.tabIndex = -1;
    canvas.setAttribute('aria-label', 'Blue 3D sculpture.');
    canvas.removeAttribute('aria-keyshortcuts');
    hero.classList.remove('interactive', 'rendered', 'moving');
  }
  new ResizeObserver(() => {
    if (draw) requestDraw();
  }).observe(canvas);
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting && !gl.isContextLost();
    updateMotion();
    if (draw) requestDraw();
  }).observe(canvas);
  document.addEventListener('visibilitychange', updateMotion);
  reduce.addEventListener('change', (event) => {
    paused = event.matches;
    updateMotion();
  });
  motion.addEventListener('click', () => {
    paused = !paused;
    updateMotion();
  });
  updateMotion();
  canvas.tabIndex = 0;
  canvas.setAttribute('aria-label', 'Blue 3D sculpture. Drag or use arrow keys to rotate. Home resets the view.');
  canvas.setAttribute('aria-keyshortcuts', 'ArrowLeft ArrowRight ArrowUp ArrowDown Home');
  canvas.addEventListener('webglcontextlost', fallback);
  canvas.addEventListener('pointerdown', (e) => {
    if (!e.isPrimary || e.button !== 0) return;
    canvas.setPointerCapture(e.pointerId);
    drag = { x: e.clientX, y: e.clientY, startX: x, startY: y };
  });
  canvas.addEventListener('lostpointercapture', () => {
    drag = null;
    baseX = targetX;
    baseY = targetY;
  });
  canvas.addEventListener('pointermove', (e) => {
    if (!e.isPrimary) return;
    if (drag) {
      targetY = drag.startY - (e.clientX - drag.x) * 0.009;
      targetX = drag.startX - (e.clientY - drag.y) * 0.009;
      requestDraw();
    } else if (!paused && e.pointerType === 'mouse') {
      targetY = baseY - 0.32 * (e.offsetX / canvas.clientWidth - 0.5);
      targetX = baseX + 0.32 * (e.offsetY / canvas.clientHeight - 0.5);
      requestDraw();
    }
  });
  canvas.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowLeft') targetY += 0.22;
    else if (e.key === 'ArrowRight') targetY -= 0.22;
    else if (e.key === 'ArrowUp') targetX += 0.22;
    else if (e.key === 'ArrowDown') targetX -= 0.22;
    else if (e.key === 'Home') targetX = targetY = 0;
    else return;
    baseX = targetX;
    baseY = targetY;
    e.preventDefault();
    requestDraw();
  });
}
sculpture();
