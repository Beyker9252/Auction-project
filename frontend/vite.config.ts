import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  //Порт зафиксирован: бекэнд разрешает только localhost:5173 и 127.0.0.1:5173
  server: { port: 5173, strictPort: true },
})
