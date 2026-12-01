import * as T from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

export async function openLeafPower(host, data, getMode) {
  const gltf = await new GLTFLoader().loadAsync('./3hp.glb');
  const model = gltf.scene;
  const scene = new T.Scene();
  scene.background = new T.Color(0xefeee7);
  model.rotation.x -= Math.PI / 2;
  scene.add(model);
  const original = [];
  model.traverse(node => {
    const index = gltf.parser.associations.get(node)?.nodes;
    if (index !== undefined) node.userData.cadName = gltf.parser.json.nodes[index].name;
    if (node.isMesh) original.push(node);
  });
  const camera = new T.PerspectiveCamera(34, 1, .1, 600);
  const renderer = new T.WebGLRenderer({antialias:true});
  renderer.setPixelRatio(Math.min(devicePixelRatio,2));
  host.append(renderer.domElement);
  const orbit = new OrbitControls(camera,renderer.domElement);
  const draw = () => renderer.render(scene,camera);
  orbit.addEventListener('change',draw);
  scene.add(new T.HemisphereLight(0xffffff,0x8d9687,2.8));
  const light = new T.DirectionalLight(0xffffff,2);
  light.position.set(-60,80,-80);
  scene.add(light);
  const groups = {};
  const materials = {};
  const cube = new T.BoxGeometry();
  for (const [mode,parts] of Object.entries(data.modes)) {
    const group = new T.Group();
    group.rotation.x = Math.PI;
    groups[mode] = group;
    scene.add(group);
    for (const [name,kind,a,b] of parts) {
      if (['左LED基板','右LED基板','旧ジャック基板'].includes(name)) continue;
      materials[kind] ??= new T.MeshStandardMaterial({
        color:data.colors[kind],transparent:['plug','tool'].includes(kind),
        opacity:kind==='tool'?.24:kind==='plug'?.48:1
      });
      const mesh = new T.Mesh(cube,materials[kind]);
      mesh.position.fromArray(a.map((v,i)=>(v+b[i])/2));
      mesh.scale.fromArray(a.map((v,i)=>b[i]-v));
      group.add(mesh);
    }
  }
  function select(mode) {
    for (const part of original) {
      // GLTFLoader can put primitive meshes below a named CAD group.
      let owner = part;
      while (owner.parent && !owner.userData.cadName) owner = owner.parent;
      const name = owner.userData.cadName ?? "";
      part.visible = mode==='leaf' ? name==='left_leaf_pcb_A7' || /^left_(D|C|J)\d/.test(name)
        : data.nodes.includes(name) && !data.retired.includes(name) && !name.endsWith('_60.8')
          && !name.includes('_optical');
    }
    for (const [key,group] of Object.entries(groups)) group.visible=mode===key;
    orbit.target.set(6,-65,-27);
    camera.position.set(-58,-71,-95);
    orbit.update();
    draw();
  }
  const observer = new ResizeObserver(() => {
    const {clientWidth:w,clientHeight:h}=host;
    renderer.setSize(w,h);
    camera.aspect=w/h;
    camera.updateProjectionMatrix();
    draw();
  });
  observer.observe(host);
  select(getMode());
  window.addEventListener('pagehide',()=>{
    observer.disconnect();
    orbit.dispose();
    scene.traverse(node=>{
      if (!node.isMesh) return;
      node.geometry.dispose();
      for (const material of [].concat(node.material)) material.dispose();
    });
    renderer.dispose();
  },{once:true});
  return select;
}
