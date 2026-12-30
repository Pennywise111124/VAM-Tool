import { getToken } from '/@/utils/auth';
import { VamError } from '../../../../shared/vam';

// Only for the existing read-only catalogue. VAM requests use shared/vam.ts.
async function catalogue(path: string) {
  const res = await fetch('/api/' + path, {headers: {Authorization: 'Bearer ' + (getToken() || '').replace(/^Bearer\s+/i,'')}});
  if (!res.ok) throw new VamError(res.status, 'CATALOGUE', 'The classes could not be read. Check your access and the attached datasets.');
  const result = await res.json();
  if (!result.data) throw new Error('The classes could not be read. Check that you own the dataset.');
  return result.data;
}

export async function pages(path: string) {
  const items: any[] = [];
  for (let page = 1; ; page++) {
    const data = await catalogue(path + (path.includes('?') ? '&' : '?') + 'pageNo=' + page + '&pageSize=100');
    if (!Array.isArray(data.list) || data.pageNo !== page) throw new Error('Could not read page ' + page);
    items.push(...data.list);
    if (items.length >= data.total) return items;
    if (!data.list.length) throw new Error('The list changed while loading. Please try again.');
  }
}

interface Row { id: number; name: string; files: { folder: string; file_id: number }[] }
/** A dataset as the project page needs it, from either API */
interface Source { id: number; rows: Row[]; types: any[]; bound: boolean }

/** A dataset outside the project comes from the original API, which is closed once it is bound. */
async function readFree(id: number): Promise<Source> {
  const [rows, types] = await Promise.all([pages('data/findByPage?datasetId=' + id), catalogue('datasetClass/findAll/' + id)]);
  return {id, bound: false,
    types: types.map((c: any) => ({class_id: c.id, name: c.name})),
    rows: rows.map((row: any) => ({id: row.id, name: row.name,
      files: row.content.flatMap((c: any) => (c.files || []).map((f: any) => ({folder: c.name, file_id: f.fileId})))}))};
}
/** A bound dataset comes from the project itself, see GET /projects/{p}/datasets. */
export function readBound(dataset: any): Source {
  return {id: dataset.dataset_id, bound: true, types: dataset.classes,
    rows: dataset.data.map((row: any) => ({id: row.data_id, name: row.name, files: row.files}))};
}

function prepare({id, rows, types, bound}: Source, cloud: boolean, classes: any[]) {
  if (!types.length || !rows.length) throw new Error('Dataset #' + id + ' needs classes and data.');
  const frames = new Map<number, any[]>();
  for (const row of rows) {
    if (!/^\d+$/.test(row.name)) throw new Error('Frame names must be numbers. Check dataset #' + id);
    const idx = Number(row.name);
    if (!Number.isSafeInteger(idx) || frames.has(idx)) throw new Error('A frame number is not valid or is repeated in dataset #' + id);
    const file = (pattern: RegExp) => {
      const matched = row.files.filter(f => pattern.test(f.folder));
      if (matched.length !== 1 || !matched[0].file_id) throw new Error('Frame ' + idx + ' has a missing or repeated file in dataset #' + id);
      return matched[0].file_id;
    };
    const base = {dataset_id: id, data_id: row.id};
    frames.set(idx, cloud ? [
      {...base, sensor_key:'TOP', asset_key:'cloud', file_id:file(/point_cloud/)},
      {...base, sensor_key:'FRONT', asset_key:'calibration', file_id:file(/camera_config/)}
    ] : [{...base, sensor_key:'FRONT', asset_key:'image', file_id:file(/^image/)}]);
  }
  const mapping = types.map((c:any) => ({
    class_id:c.class_id, name:c.name,
    key:c.key || classes.find(k=>k.key===c.name || k.name===c.name)?.key || ''
  }));
  return {frames, binding:{dataset_id:id, classes:mapping, bound}};
}

/** Frames of the image dataset with the clouds of the other one, if there is one */
export function combine(image: Source, lidar: Source | null, classes: any[]) {
  const img = prepare(image,false,classes);
  const pc = lidar ? prepare(lidar,true,classes) : null;
  if (pc && pc.frames.size!==img.frames.size) throw new Error('The image and LiDAR datasets have a different number of frames.');
  const frames = Array.from(img.frames.keys()).sort((a,b)=>a-b).map(idx=>{
    if (pc && !pc.frames.has(idx)) throw new Error('No LiDAR for frame '+idx);
    return {idx,assets:[...img.frames.get(idx)!,...(pc?.frames.get(idx) || [])]};
  });
  return {frames, datasets:pc?[img.binding,pc.binding]:[img.binding]};
}

/** Reads both datasets before the first binding, or again after it. Stores ids only, never signed links. */
export async function prepareSequence(image:number, lidar:number, classes:any[], known:any[] = []) {
  const read = (id: number) => {
    const dataset = known.find(e => e.dataset_id === id);
    return dataset ? readBound(dataset) : readFree(id);
  };
  const [img, pc] = await Promise.all([read(image), lidar ? read(lidar) : null]);
  return combine(img, pc, classes);
}

/** The bound datasets to go on with. The newest of each type is the best guess, the person can choose others. */
export function boundChoice(known: any[]) {
  const last = (type: string) => known.filter(e => e.type === type).map(e => e.dataset_id).sort((a,b)=>b-a)[0] || 0;
  return {image: last('IMAGE'), lidar: last('LIDAR_FUSION')};
}
