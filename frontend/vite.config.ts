import {defineConfig} from 'vitest/config';
import react from '@vitejs/plugin-react';
import tailwind from '@tailwindcss/vite';
export default defineConfig({
  base: './', plugins:[react(),tailwind()],
  build:{license:{fileName:'third-party-licenses.md'}},
  server:{host:'127.0.0.1',proxy:{'/api':{target:process.env.EVALFORGE_API_TARGET||'http://127.0.0.1:8000',changeOrigin:false,rewrite:p=>p.replace(/^\/api(?=\/)/,'')}}},
  test:{environment:'jsdom',include:['src/**/*.test.{ts,tsx}'],setupFiles:['./src/test-setup.ts']},
});
