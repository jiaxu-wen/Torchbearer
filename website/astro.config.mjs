import { defineConfig } from 'astro/config';

export default defineConfig({
  site: 'https://jiaxu-wen.github.io',
  base: '/Torchbearer',
  trailingSlash: 'always',
  output: 'static',
  devToolbar: { enabled: false },
});
