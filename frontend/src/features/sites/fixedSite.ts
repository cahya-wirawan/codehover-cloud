import { createContext } from "react";

/** A site served at its own custom domain (T25): the address comes from the domain, and its pages live at
 * the root (/, /code, /search, /guide/…) instead of under /sites/<owner>/<project>. */
export const FixedSite = createContext<{ owner: string; project: string } | null>(null);
