import { futureModel } from './future-models.js';
const metal = { surface: 3 };
const gold = { surface: 6 };
const wood = { surface: 2 };

export function sculpture({ box, ring, triangle }, model, height, scale, accent, id) {
  const metalGray = '#859398';
  const warmGold = '#cf9f50';
  const base = (x, y, z, w, h, d, color, options = metal) =>
    box(x * scale, height + y * scale, z * scale, w * scale, h * scale, d * scale, color, options);
  const loop = (x, y, z, radius, tube, tilt, color) =>
    ring(x * scale, height + y * scale, z * scale, radius * scale, tube * scale, tilt, color);

  function polygon(x, y, z, rx, ry, depth, sides, color, axis = 'z') {
    const point = (angle, cap) => {
      const a = rx * Math.cos(angle), b = ry * Math.sin(angle), c = cap * depth / 2;
      return (axis === 'y' ? [x + a, y + c, z + b] : [x + a, y + b, z + c])
        .map((value, i) => value * scale + (i === 1 ? height : 0));
    };
    for (let i = 0; i < sides; i++) {
      const a = 2 * Math.PI * i / sides, b = 2 * Math.PI * (i + 1) / sides;
      const front = axis === 'y' ? [0, 1, 0] : [0, 0, 1];
      const mid = (a + b) / 2;
      const normal = axis === 'y' ? [Math.cos(mid), 0, Math.sin(mid)] : [Math.cos(mid), Math.sin(mid), 0];
      const middle = [x * scale, height + y * scale, z * scale];
      triangle([middle.map((v, j) => v + front[j] * depth * scale / 2), point(a, 1), point(b, 1)], front, color);
      triangle([middle.map((v, j) => v - front[j] * depth * scale / 2), point(b, -1), point(a, -1)], front.map(v => -v), color);
      triangle([point(a, -1), point(b, -1), point(a, 1)], normal, color);
      triangle([point(b, -1), point(b, 1), point(a, 1)], normal, color);
    }
  }

  if (['pernicies','scire','apternasis','samuel','enquete','famille','recueil','lune','veille'].includes(model)) {
    futureModel(model, base, polygon, loop);
    return;
  }

  switch (model) {
    case 'webb':
      for (let q = -2; q <= 2; q++) {
        for (let r = -2; r <= 2; r++) {
          if (Math.abs(q + r) > 2 || (q === 0 && r === 0)) continue;
          polygon(q * .37, (r + q / 2) * .426 + .14, .09, .237, .237, .041, 6,
            ['#d3a250', '#f0d18a', '#b18547', '#e9bc6c'][(q * 3 + r + 16) % 4]);
        }
      }
      for (let layer = 0; layer < 5; layer++) {
        polygon(0, -.99 - layer * .026, -.21, 1.16 - layer * .033, .63, .018, 6, '#a2adb6', 'y');
      }
      base(0, -.5, -.11, .13, .85, .13, metalGray);
      polygon(0, .14, .53, .13, .13, .05, 8, warmGold);
      break;
    case 'helix':
      for (let i = 0; i < (id === 'arn' ? 19 : 12); i++) {
        const a = i * .65, y = i * .073;
        const x = Math.sin(a) * .24, z = Math.cos(a) * .24;
        polygon(x, y, z, .11, .10, .13, 8, accent, 'y');
        if (id !== 'arn') polygon(-x, y, -z, .105, .095, .13, 8, '#d6bc84', 'y');
        base(x * 1.18, y, z * 1.12, .17, .032, .10, '#c3d5d5');
      }
      break;
    case 'detector':
      base(0, .42, -.17, 1.13, .92, .17, '#3a454b');
      for (const [radius, tone] of [[.62, '#9d7062'], [.50, warmGold], [.37, accent], [.20, '#a7b9ba']]) {
        loop(0, .59, 0, radius, .055, 0, tone);
      }
      for (let i = 0; i < 12; i++) {
        const a = i * Math.PI / 6;
        polygon(.58 * Math.cos(a), .59 + .58 * Math.sin(a), .09, .047, .047, .08, 6, '#eab476');
      }
      polygon(0, .59, .08, .11, .11, .14, 8, '#9fd1da');
      break;
    case 'vault':
      base(0, -.07, 0, 1.46, .22, .96, '#796d62');
      base(0, .13, -.15, 1.16, .30, .65, '#8c8d77');
      base(0, .36, 0, .64, .69, .65, '#9c9b8e');
      base(0, .33, .34, .27, .49, .025, '#333d40');
      base(0, .63, .35, .59, .07, .027, accent);
      for (const x of [-.50, .50]) base(x, .12, .27, .26, .07, .40, '#dbd2b7');
      break;
    case 'plane':
      base(0, .02, 0, 2.46, .057, .42, '#233848');
      for (let panel = -9; panel <= 9; panel++) {
        base(panel * .127, .06, -.025, .108, .013, .36, panel % 2 ? '#526c91' : '#405775');
      }
      base(0, -.011, .1, .14, .115, 1.48, '#dbded2');
      base(0, .09, .48, .094, .098, .29, '#597887');
      base(0, .025, -.62, .60, .039, .23, '#ebeee4');
      base(0, .14, -.62, .055, .27, .23, '#b6c0b9');
      for (const x of [-.84, -.36, .36, .84]) {
        base(x, -.065, .18, .082, .09, .22, '#d5d7cf');
        base(x, -.065, .314, .24, .024, .012, '#6d553c', wood);
      }
      break;
    case 'hand':
      for (const offset of [-.64, .27]) {
        base(offset, .32, 0, .34, .48, .15, offset < 0 ? '#b44f39' : accent);
        base(offset, .06, 0, .26, .29, .14, '#d1a26d');
        for (let i = 0; i < 4; i++) {
          const x = offset + (i - 1.5) * .085, h = [.24, .35, .39, .29][i];
          base(x, .56 + h / 2, 0, .068, h, .09, offset < 0 ? '#d98156' : '#d7b27c');
          polygon(x, .63, .051, .022, .022, .026, 6, '#534b4b');
        }
        base(offset + .22, .39, .015, .096, .26, .095, '#d6a86f');
      }
      break;
    case 'scroll':
      base(.15, .02, .08, 1.71, .06, .82, '#c9a878', wood);
      for (let k = 0; k < 2; k++) {
        polygon(-.53 + k * 1.35, .13, .09, .095, .11, .11, 12, '#5c4137', 'y');
        base(-.53 + k * 1.35, .10, .10, .18, .19, .90, '#583f34', wood);
      }
      for (let j = 0; j < 5; j++) {
        for (let i = 0; i < 15; i++) {
          const length = i % 4 === 2 ? .028 : .050;
          base(-.39 + i * .075, .052, -.24 + .137 * j, length, .004, .019, '#443229', wood);
        }
      }
      break;
    case 'pigment':
      base(0, -.035, 0, 1.37, .25, .79, '#3e2630');
      for (let i = 0; i < 25; i++) {
        const x = .45 * Math.sin(i * 2.1), z = .31 * Math.cos(i * 3.2);
        const y = .19 + Math.max(0, .48 - Math.abs(x) - Math.abs(z)) * 1.27;
        polygon(x, y * .50, z, .13, .15, y, 5, ['#253c95', '#386ade', '#1d358e', '#285ac2'][i % 4], 'y');
      }
      break;
    case 'helicopter':
      if (id === 'hywind') {
        base(0, .13, 0, .95, .10, .67, '#447787');
        base(0, .59, 0, .07, .88, .07, '#d3d9d4');
        polygon(0, 1.06, .02, .15, .15, .10, 3, '#e7e9dd');
        for (let blade = 0; blade < 3; blade++) {
          const a = blade * 2 * Math.PI / 3;
          for (let j = 1; j <= 10; j++) base(j * Math.sin(a) * .057, 1.06 + j * Math.cos(a) * .057, .09, .060, .071, .027, '#dedbcf');
        }
      } else {
        base(0, .12, 0, .65, .34, .42, warmGold, gold);
        base(0, .52, 0, .049, .52, .059, metalGray);
        base(0, .76, 0, 1.50, .032, .091, '#36383c');
        base(0, .82, 0, .09, .032, 1.34, '#474a4f');
      }
      break;
    case 'rocket':
    case 'capsule':
      polygon(0, .42, 0, .23, .23, .86, 12, '#c3c4b8', 'y');
      polygon(0, .90, 0, .16, .16, .13, 12, accent, 'y');
      polygon(0, .49, .23, .11, .11, .034, 12, '#4f7c88');
      break;
    case 'lander':
      base(0, .26, 0, .75, .39, .64, warmGold, gold);
      for (const x of [-.48, .48]) {
        for (const z of [-.35, .35]) base(x, .065, z, .08, .38, .08, metalGray);
        base(x * 1.52, .29, 0, .53, .055, .37, '#465986');
      }
      polygon(0, .59, .01, .28, .17, .056, 11, '#b9c9c4');
      break;
    case 'vial':
      for (const [x, color, h] of [[-.35, '#719f8d', .49], [0, accent, .63], [.35, '#a1beb5', .39]]) {
        polygon(x, h / 2 - .09, 0, .112, .11, h, 12, color, 'y');
        polygon(x, h - .07, 0, .114, .11, .08, 12, '#b4a07d', 'y');
        base(x, h * .43, .108, .15, .13, .009, '#ded6ba');
      }
      break;
    case 'fossil':
    case 'cells':
      base(0, -.08, 0, 1.29, .12, .77, model === 'fossil' ? '#82745d' : '#547275', wood);
      for (let i = 0; i < 8; i++) {
        const x = (i - 3.5) * .138, z = .18 * Math.sin(i * 1.75);
        polygon(x, .04 + (i % 3) * .074, z, .17, .15, .12, 7, model === 'fossil' ? '#cab888' : accent, 'y');
      }
      break;
    case 'ship':
      polygon(0, .06, 0, .78, .29, .28, 8, '#594034', 'y');
      base(0, .24, 0, .91, .12, .34, '#c3a979', wood);
      for (const x of [-.40, .12, .39]) {
        base(x, .48, 0, .027, .61, .027, '#6a4e37', wood);
        base(x, .51, 0, .29, .25, .021, '#d7c6a9');
      }
      break;
    case 'chip':
    case 'book':
      base(0, .08, 0, 1.12, .22, .65, model === 'chip' ? '#405d54' : '#70533d');
      base(0, .20, 0, .75, .043, .46, model === 'chip' ? '#26393b' : '#ddd3ac');
      for (let i = -4; i <= 4; i++) {
        base(i * .096, .235, 0, .034, .024, .45, model === 'chip' ? warmGold : '#a59978');
      }
      break;
    default:
      loop(-.23, .31, 0, .37, .062, -.65, accent);
      loop(.23, .31, 0, .37, .062, .61, warmGold);
  }
}
