import { FlatCompat } from "@eslint/eslintrc";

const compat = new FlatCompat({ baseDirectory: import.meta.dirname });

const config = [
  // Generated files: Next writes next-env.d.ts, openapi-typescript writes api.ts.
  { ignores: [".next/**", "node_modules/**", "next-env.d.ts", "src/types/api.ts"] },
  ...compat.extends("next/core-web-vitals", "next/typescript"),
];

export default config;
