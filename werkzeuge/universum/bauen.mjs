/* Baut Leiste und Spalten aus @basis-app/ui zu zwei Dateien ohne weitere Abhängigkeit:
     npm ci --ignore-scripts && npm run build      → gebaut/oberflaeche.js und gebaut/oberflaeche.css
   Danach baut werkzeuge/webseite.py die Seite. Die Fassung der Basis-App steht in package.json; Dependabot hebt sie an. */
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { build } from 'esbuild';

const lies = pfad => readFile(new URL(pfad, import.meta.url), 'utf8');
const fassung = async paket => JSON.parse(await lies(`node_modules/${paket}/package.json`)).version;
const herkunft = `/*! Enthält @basis-app/ui ${await fassung('@basis-app/ui')} (Apache-2.0, https://github.com/motom001/basis-app) und preact ${await fassung('preact')}:
${await lies('node_modules/preact/LICENSE')}*/`;

const gemeinsam = { bundle: true, minify: true, write: false, absWorkingDir: new URL('.', import.meta.url).pathname };
const js = await build({
  ...gemeinsam,
  entryPoints: ['oberflaeche.jsx'],
  format: 'iife',
  target: 'es2022',
  jsx: 'automatic',
  jsxImportSource: 'preact',
  alias: { react: 'preact/compat', 'react-dom': 'preact/compat', 'react/jsx-runtime': 'preact/jsx-runtime' },
  banner: { js: herkunft },
});
const css = await build({ ...gemeinsam, entryPoints: ['oberflaeche.css'] });

/* Die Fläche liegt in einem Shadow DOM: Was die Basis-App auf :root setzt, gilt hier für den Wirt. */
const stil = css.outputFiles[0].text.replace(/:root((?::not\([^)]*\)|\[[^\]]*\])*)/g, (_, bedingung) =>
  bedingung ? `:host(${bedingung})` : ':host',
);
if (stil.includes(':root') || !stil.includes(':host{--ba-ground'))
  throw new Error('Farben der Basis-App nicht wie erwartet, bitte bauen.mjs anpassen');

await mkdir(new URL('gebaut/', import.meta.url), { recursive: true });
await writeFile(new URL('gebaut/oberflaeche.js', import.meta.url), js.outputFiles[0].text);
await writeFile(new URL('gebaut/oberflaeche.css', import.meta.url), stil);
console.log(`Oberfläche gebaut: ${js.outputFiles[0].text.length} Zeichen Skript, ${stil.length} Zeichen Stil`);
