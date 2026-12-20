// Runs the smoke test inside workerd, the Cloudflare Workers runtime, through Miniflare.
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { Miniflare } from 'miniflare';

// Module names are paths from the package root, from which workerd resolves relative imports.
const root = fileURLToPath(new URL('../..', import.meta.url));
const built = readdirSync(join(root, 'dist')).filter((name) => name.endsWith('.js'));
const names = [
  'test/runtime/worker.js',
  'test/runtime/smoke.js',
  ...built.map((name) => `dist/${name}`),
];

const worker = new Miniflare({
  workers: [
    {
      config: {
        name: 'smoke',
        compatibilityDate: '2026-07-01',
        manifest: {
          mainModule: names[0],
          modulesRoot: root,
          modules: Object.fromEntries(
            names.map((name) => [
              name,
              { type: 'esm', contents: readFileSync(join(root, name), 'utf8') },
            ]),
          ),
        },
      },
    },
  ],
});
try {
  const response = await worker.dispatchFetch('http://localhost/');
  const body = await response.text();
  if (!response.ok) throw new Error(body);
  console.log('extralt works on Cloudflare Workers (workerd)');
} finally {
  await worker.dispose();
}
