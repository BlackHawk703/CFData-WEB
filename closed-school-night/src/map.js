/** @typedef {'wall'|'floor'|'door'|'glass'|'carpet'|'stairs'} TileKind */

export const TILE = 32;

/** @type {Record<string, number>} */
export const T = {
  WALL: 1,
  FLOOR: 0,
  DOOR: 2,
  GLASS: 3,
  CARPET: 4,
  STAIRS: 5,
};

/**
 * Build a compact school floor: west classrooms, central hall, east offices.
 * Coordinates are tile indices.
 */
export function buildSchoolMap() {
  const W = 48;
  const H = 36;
  /** @type {number[][]} */
  const grid = Array.from({ length: H }, () => Array(W).fill(T.WALL));

  const fill = (x0, y0, x1, y1, kind) => {
    for (let y = y0; y <= y1; y++) {
      for (let x = x0; x <= x1; x++) {
        if (x >= 0 && y >= 0 && x < W && y < H) grid[y][x] = kind;
      }
    }
  };

  // Outer shell floor
  fill(1, 1, W - 2, H - 2, T.FLOOR);

  // Exterior walls restored as borders handled by initial WALL; carve rooms carefully.
  // Reset to wall then carve corridors/rooms.
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) grid[y][x] = T.WALL;

  // Main west-east corridor
  fill(2, 16, 45, 19, T.FLOOR);
  // North wing corridor
  fill(2, 4, 45, 6, T.FLOOR);
  // South wing corridor
  fill(2, 28, 45, 30, T.FLOOR);
  // Vertical connectors
  fill(8, 4, 10, 30, T.FLOOR);
  fill(22, 4, 25, 30, T.CARPET);
  fill(37, 4, 39, 30, T.FLOOR);

  // Classrooms west
  const rooms = [
    { x0: 2, y0: 7, x1: 7, y1: 15, door: { x: 5, y: 15 }, id: 'c1', name: '高一·1 班' },
    { x0: 2, y0: 20, x1: 7, y1: 27, door: { x: 5, y: 20 }, id: 'c2', name: '高一·2 班' },
    { x0: 11, y0: 7, x1: 21, y1: 15, door: { x: 16, y: 15 }, id: 'c3', name: '高二·礼堂侧室' },
    { x0: 11, y0: 20, x1: 21, y1: 27, door: { x: 16, y: 20 }, id: 'c4', name: '体育器材室' },
    { x0: 26, y0: 7, x1: 36, y1: 15, door: { x: 31, y: 15 }, id: 'office', name: '教师办公室' },
    { x0: 26, y0: 20, x1: 36, y1: 27, door: { x: 31, y: 20 }, id: 'lab', name: '理化准备室' },
    { x0: 40, y0: 7, x1: 45, y1: 15, door: { x: 40, y: 11 }, id: 'archive', name: '档案室' },
    { x0: 40, y0: 20, x1: 45, y1: 27, door: { x: 40, y: 23 }, id: 'boiler', name: '配电间' },
    { x0: 20, y0: 1, x1: 27, y1: 3, door: { x: 23, y: 4 }, id: 'roof', name: '天台通道' },
  ];

  for (const r of rooms) {
    fill(r.x0, r.y0, r.x1, r.y1, T.FLOOR);
    // desks hints as darker floor patches later via props
  }

  // Entrance lobby south
  fill(20, 31, 27, 34, T.CARPET);
  fill(23, 34, 24, 34, T.STAIRS);

  // Glass windows on corridor walls (visual only, still blocked)
  for (let x = 12; x <= 20; x++) {
    if (grid[15][x] === T.WALL) grid[15][x] = T.GLASS;
    if (grid[20][x] === T.WALL) grid[20][x] = T.GLASS;
  }

  /** @type {Record<string, any>} */
  const doors = {};
  for (const r of rooms) {
    grid[r.door.y][r.door.x] = T.DOOR;
    doors[r.id] = {
      id: r.id,
      name: r.name,
      x: r.door.x,
      y: r.door.y,
      open: r.id === 'c1' || r.id === 'c2' || r.id === 'c3' || r.id === 'c4',
      locked: r.id === 'office' || r.id === 'archive' || r.id === 'roof' || r.id === 'boiler',
      lockType:
        r.id === 'office'
          ? 'code'
          : r.id === 'archive'
            ? 'key'
            : r.id === 'boiler'
              ? 'fuse'
              : r.id === 'roof'
                ? 'seals'
                : null,
    };
  }

  // Lab starts unlocked but empty-ish; archive needs key from lab; boiler needs fuse; roof needs 3 seals

  /** Interactables / pickups */
  const entities = [
    {
      id: 'note-board',
      type: 'note',
      x: 4.5,
      y: 9.5,
      room: 'c1',
      title: '黑板上的板书残迹',
      text: '值班口令提示：\n青 = 7\n岚 = 3\n夜 = 9\n\n旁注：办公室门锁顺序是「岚·青·夜」。',
    },
    {
      id: 'note-desk',
      type: 'note',
      x: 5.5,
      y: 24.5,
      room: 'c2',
      title: '课桌夹层里的纸条',
      text: '别走中廊。校工老周今晚不对劲。\n手电别对着玻璃窗晃。\n——同学',
    },
    {
      id: 'seal-a',
      type: 'item',
      x: 15.5,
      y: 10.5,
      room: 'c3',
      itemId: 'seal_wind',
      name: '校徽碎片·风',
      desc: '铜绿色碎片，边缘刻着「风」。',
    },
    {
      id: 'baton-hint',
      type: 'note',
      x: 14.5,
      y: 23.5,
      room: 'c4',
      title: '器材室告示',
      text: '备用保险片存放：理化准备室柜后。\n天台通道需三枚校徽碎片齐备。',
    },
    {
      id: 'notebook',
      type: 'item',
      x: 30.5,
      y: 10.5,
      room: 'office',
      itemId: 'notebook',
      name: '你的笔记本',
      desc: '封皮有水渍。最后一页写着：她说的花会说谎。',
      requiresDoorOpen: 'office',
    },
    {
      id: 'note-office',
      type: 'note',
      x: 28.5,
      y: 9.5,
      room: 'office',
      title: '未寄出的处分记录',
      text: '青岚中学夜间封闭后，仍有人在三号楼梯听见脚步。\n档案室钥匙在准备室铁柜。\n若听见「花」说话——不要回答真话。',
    },
    {
      id: 'archive-key',
      type: 'item',
      x: 33.5,
      y: 24.5,
      room: 'lab',
      itemId: 'archive_key',
      name: '档案室钥匙',
      desc: '铜钥匙，挂牌写着「档-02」。',
    },
    {
      id: 'fuse',
      type: 'item',
      x: 28.5,
      y: 25.5,
      room: 'lab',
      itemId: 'fuse',
      name: '备用保险片',
      desc: '发黄的陶瓷保险片。',
    },
    {
      id: 'seal-b',
      type: 'item',
      x: 43.5,
      y: 10.5,
      room: 'archive',
      itemId: 'seal_moon',
      name: '校徽碎片·月',
      desc: '银白碎片，边缘刻着「月」。',
      requiresDoorOpen: 'archive',
    },
    {
      id: 'note-archive',
      type: 'note',
      x: 42.5,
      y: 12.5,
      room: 'archive',
      title: '归档失败的口述笔录',
      text: '问：你在天台上看到了什么？\n答：一朵不会谢的花。它问我同学去哪了。\n我撒了谎，它就让我走了。',
    },
    {
      id: 'seal-c',
      type: 'item',
      x: 43.5,
      y: 24.5,
      room: 'boiler',
      itemId: 'seal_night',
      name: '校徽碎片·夜',
      desc: '深青碎片，边缘刻着「夜」。',
      requiresDoorOpen: 'boiler',
    },
    {
      id: 'exit-choice',
      type: 'choice',
      x: 23.5,
      y: 2.2,
      room: 'roof',
      title: '天台的声音',
    },
  ];

  const spawn = { x: 23.5, y: 33.5 };
  const stalkerSpawn = { x: 24.5, y: 17.5 };

  return { W, H, grid, doors, entities, rooms, spawn, stalkerSpawn };
}

export function blocksMovement(kind, doorOpen) {
  if (kind === T.WALL || kind === T.GLASS) return true;
  if (kind === T.DOOR && !doorOpen) return true;
  return false;
}

export function floorColor(kind) {
  switch (kind) {
    case T.FLOOR:
      return '#4d6573';
    case T.CARPET:
      return '#5a6e78';
    case T.STAIRS:
      return '#667882';
    case T.DOOR:
      return '#a06a40';
    case T.GLASS:
      return '#3a5560';
    default:
      return '#121a22';
  }
}
