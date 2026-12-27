import typescript from '@rollup/plugin-typescript';
import resolve from '@rollup/plugin-node-resolve';
import json from '@rollup/plugin-json';
import terser from '@rollup/plugin-terser';
import fs from 'node:fs';
import path from 'node:path';

const BUNDLE = 'github-sankey-card.js';
const INTEGRATION_FRONTEND_DIR = path.resolve(
  '..',
  'custom_components',
  'github_stats',
  'frontend'
);

function copyToIntegrationPlugin() {
  return {
    name: 'copy-to-integration',
    writeBundle() {
      const source = path.resolve('dist', BUNDLE);
      if (fs.existsSync(source)) {
        fs.mkdirSync(INTEGRATION_FRONTEND_DIR, { recursive: true });
        fs.copyFileSync(source, path.join(INTEGRATION_FRONTEND_DIR, BUNDLE));
      }
    },
  };
}

export default {
  input: 'src/index.ts',
  output: {
    file: `dist/${BUNDLE}`,
    format: 'es',
    inlineDynamicImports: true,
    sourcemap: false,
  },
  plugins: [
    resolve(),
    json(),
    typescript({ tsconfig: './tsconfig.json' }),
    terser({ format: { comments: false } }),
    copyToIntegrationPlugin(),
  ],
};
