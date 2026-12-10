/** Конфигурация Next.js: сборка `standalone` для Docker-образа и включённый React Compiler. */
import type { NextConfig } from "next";
const config: NextConfig = { output: "standalone", reactCompiler: true };
export default config;
