import { defineConfig } from 'vite';

export default defineConfig({
  // The published site lives beneath gislab.se/lab/.
  base: process.env.VITE_BASE_PATH ?? '/lab/salenfjallen-3d/',
});
