import fs from "node:fs";
import path from "node:path";

/**
 * IMPORTANTE: no se importa "typescript" a secas.
 *
 * TypeScript 7 (el compilador nativo) no incluye la API programática
 * (createSourceFile, ScriptTarget, forEachChild, ...); se espera en la 7.1.
 * Para seguir usando el AST en este script, "typescript-ast" es un alias de
 * npm que instala TypeScript 5.9.3 solo para esto:
 *
 *   npm install -D typescript-ast@npm:typescript@5.9.3
 *
 * Cuando la API de TypeScript 7.1 sea estable se podrá migrar y eliminar
 * el alias.
 */
import ts from "typescript-ast";

import { resources } from "../src/i18n/resources";

type Locale = keyof typeof resources;

type Namespace = keyof typeof resources.es;

const requiredNamespaces = [
  "common",
  "auth",
  "organizations",
  "dashboard",
  "crm",
  "tasks",
  "approvals",
  "admin",
] as const;

const errors: string[] = [];

function getSourceFiles(directory: string): string[] {
  const result: string[] = [];

  for (const entry of fs.readdirSync(directory, {
    withFileTypes: true,
  })) {
    const fullPath = path.join(directory, entry.name);

    if (entry.isDirectory()) {
      result.push(...getSourceFiles(fullPath));
      continue;
    }

    if (
      /\.(tsx|ts)$/.test(entry.name) &&
      !entry.name.endsWith(".test.ts") &&
      !entry.name.endsWith(".test.tsx")
    ) {
      result.push(fullPath);
    }
  }

  return result;
}

function getNestedValue(
  object: unknown,
  key: string,
): unknown {
  return key.split(".").reduce<unknown>((current, part) => {
    if (
      typeof current !== "object" ||
      current === null ||
      !(part in current)
    ) {
      return undefined;
    }

    return (current as Record<string, unknown>)[part];
  }, object);
}

function hasTranslation(
  locale: Locale,
  namespace: string,
  key: string,
): boolean {
  const localeResources =
    resources[locale] as Record<string, unknown>;

  const namespaceResource = localeResources[namespace];

  const namespacedValue = getNestedValue(
    namespaceResource,
    key,
  );

  if (
    typeof namespacedValue === "string" &&
    namespacedValue.length > 0
  ) {
    return true;
  }

  // Match i18next's fallbackNS configuration.
  if (namespace !== "common") {
    const commonValue = getNestedValue(
      localeResources.common,
      key,
    );

    return (
      typeof commonValue === "string" &&
      commonValue.length > 0
    );
  }

  return false;
}

function compareStructures(
  es: unknown,
  en: unknown,
  currentPath: string,
): void {
  if (
    typeof es !== "object" ||
    es === null ||
    typeof en !== "object" ||
    en === null
  ) {
    if (typeof es !== typeof en) {
      errors.push(
        `Different translation types: ${currentPath}`,
      );
    }

    return;
  }

  const esObject = es as Record<string, unknown>;
  const enObject = en as Record<string, unknown>;

  const esKeys = Object.keys(esObject);
  const enKeys = Object.keys(enObject);

  for (const key of esKeys) {
    const keyPath = `${currentPath}.${key}`;

    if (!(key in enObject)) {
      errors.push(
        `Missing English translation: ${keyPath}`,
      );

      continue;
    }

    compareStructures(
      esObject[key],
      enObject[key],
      keyPath,
    );
  }

  for (const key of enKeys) {
    if (!(key in esObject)) {
      errors.push(
        `Missing Spanish translation: ${currentPath}.${key}`,
      );
    }
  }
}

// Validate all required namespaces and their structures.
for (const namespace of requiredNamespaces) {
  const esNamespace =
    resources.es[namespace as Namespace];

  const enNamespace =
    resources.en[namespace as Namespace];

  if (!esNamespace || !enNamespace) {
    errors.push(
      `Missing namespace: ${namespace}`,
    );

    continue;
  }

  compareStructures(
    esNamespace,
    enNamespace,
    namespace,
  );
}

// Validate static translation calls in React components.
const sourceFiles = getSourceFiles(
  path.resolve("src"),
);

for (const filePath of sourceFiles) {
  const sourceText = fs.readFileSync(
    filePath,
    "utf8",
  );

  const sourceFile = ts.createSourceFile(
    filePath,
    sourceText,
    ts.ScriptTarget.Latest,
    true,
  );

  let namespace = "common";

  // Read the namespace configured in useTranslation().
  function findNamespace(node: ts.Node): void {
    if (
      ts.isCallExpression(node) &&
      ts.isIdentifier(node.expression) &&
      node.expression.text === "useTranslation"
    ) {
      const firstArgument = node.arguments[0];

      if (
        firstArgument &&
        ts.isStringLiteral(firstArgument)
      ) {
        namespace = firstArgument.text;
      }
    }

    ts.forEachChild(node, findNamespace);
  }

  findNamespace(sourceFile);

  function inspectTranslations(node: ts.Node): void {
    if (
      ts.isCallExpression(node) &&
      ts.isIdentifier(node.expression) &&
      node.expression.text === "t"
    ) {
      const firstArgument = node.arguments[0];

      // Dynamic keys are checked through the explicit
      // enum-to-translation maps in their components.
      if (
        firstArgument &&
        ts.isStringLiteral(firstArgument)
      ) {
        const key = firstArgument.text;

        for (const locale of ["es", "en"] as Locale[]) {
          if (
            !hasTranslation(
              locale,
              namespace,
              key,
            )
          ) {
            errors.push(
              `${locale}: missing ${namespace}:${key} in ${path.relative(process.cwd(), filePath)}`,
            );
          }
        }
      }
    }

    ts.forEachChild(node, inspectTranslations);
  }

  inspectTranslations(sourceFile);
}

if (errors.length > 0) {
  console.error("\nTranslation validation failed:\n");

  for (const error of errors) {
    console.error(`- ${error}`);
  }

  process.exit(1);
}

console.log(
  "i18n validation passed: namespaces, key parity and static component keys are valid.",
);