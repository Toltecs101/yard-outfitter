import { minify } from 'html-minifier-terser';
import fs from 'node:fs';
const src = fs.readFileSync(process.argv[2], 'utf8');
const out = await minify(src, {
  collapseWhitespace: true, removeComments: true, minifyCSS: true,
  minifyJS: { compress: { passes: 2 }, mangle: { toplevel: true }, format: { comments: false } },
});
fs.writeFileSync(process.argv[3], out);
console.log(src.length, '->', out.length);
