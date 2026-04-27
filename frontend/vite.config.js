import path from "path"
import { fileURLToPath } from "url"
import react from "@vitejs/plugin-react"
import { defineConfig } from "vite"

// Boilerplate pour l'environnement ESM (Vite)
const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)

export default defineConfig({
    plugins: [react()],
    server: {
        port: 5174,
        strictPort: true,
    },
    resolve: {
        alias: {
            // Lie physiquement l'alias @ au dossier src
            "@": path.resolve(__dirname, "./src"),
        },
        // Aide Vite à trouver les fichiers sans extensions
        extensions: ['.js', '.jsx', '.json']
    },
})