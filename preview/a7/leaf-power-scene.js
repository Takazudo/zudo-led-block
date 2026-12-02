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
      if (name === '絶縁ガイド軸方向キー') {
        const pin = new T.Mesh(new T.CylinderGeometry((b[1]-a[1])/2,(b[1]-a[1])/2,b[0]-a[0],48),
          materials[kind]);
        pin.rotation.z=Math.PI/2;
        pin.position.fromArray(a.map((v,i)=>(v+b[i])/2));
        group.add(pin);
        continue;
      }
      if (['左張出し','ジャック基板延長','ガイド受け'].includes(name)) {
        const outline = new T.Shape();
        outline.moveTo(a[1],a[2]);
        outline.lineTo(b[1],a[2]);
        outline.lineTo(b[1],b[2]);
        outline.lineTo(a[1],b[2]);
        outline.closePath();
        if (name === '左張出し' || name === 'ガイド受け') {
          const [y,z,diameter] = data.keyHole;
          const bore = new T.Path();
          bore.absarc(y,z,diameter/2,0,2*Math.PI,true);
          outline.holes.push(bore);
        }
        const holes = parts.filter(([label])=>label.endsWith(' 脚'));
        for (const [, ,lo,hi] of holes) {
          const y=(lo[1]+hi[1])/2,z=(lo[2]+hi[2])/2;
          if (y<=a[1] || y>=b[1] || z<=a[2] || z>=b[2]) continue;
          const path=new T.Path();
          path.absarc(y,z,data.hole/2,0,2*Math.PI,true);
          outline.holes.push(path);
          const ring=new T.Mesh(new T.RingGeometry(data.hole/2,data.pad/2,28),materials.land ??= new T.MeshStandardMaterial({color:data.colors.land,side:T.DoubleSide}));
          ring.rotation.y=Math.PI/2;
          ring.position.set(b[0]+.005,y,z);
          group.add(ring);
        }
        const board = new T.Mesh(new T.ExtrudeGeometry(outline,{
          depth:b[0]-a[0],bevelEnabled:false,curveSegments:16
        }),materials[kind]);
        board.quaternion.setFromAxisAngle(new T.Vector3(1,1,1).normalize(),2*Math.PI/3);
        board.position.x=a[0];
        group.add(board);
        continue;
      }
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
