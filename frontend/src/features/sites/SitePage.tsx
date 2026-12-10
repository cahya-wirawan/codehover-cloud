import { useQuery } from "@tanstack/react-query";
import { useContext, useEffect, useMemo, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate, useOutletContext, useParams, useSearchParams } from "react-router";

import { FolderGit2, Globe, Lock, Scale } from "lucide-react";

import { Badge } from "../../components/ui/badge";
import { PageHeader } from "../../components/ui/section";
import { ApiError } from "../../lib/api/client";
import { cn } from "../../lib/cn";
import { api, LANGUAGES, sitePath, siteSource, type ViewerSource } from "../../lib/api/resources";
import { CodeViewer } from "../viewer/CodeViewer";
import { FixedSite } from "./fixedSite";
import { GuidePanel } from "../viewer/GuidePanel";
import { SearchPanel } from "../viewer/SearchPanel";

interface SiteContext {
  source: ViewerSource;
  base: string;
}

const useSite = () => useOutletContext<SiteContext>();

/** A published site (02 S20): the same reading experience, served only through the publication
 * resolver. A withdrawn or private site the reader may not see is simply not found. */
export function SitePage() {
  const routeParams = useParams();
  const fixed = useContext(FixedSite);
  const owner = fixed?.owner ?? routeParams.owner ?? "";
  const project = fixed?.project ?? routeParams.project ?? "";
  const site = sitePath(owner, project); // 0039: /sites/<owner>/<project>
  const navigate = useNavigate();
  const location = useLocation();
  // The site's languages (FR-026): the published build and its ready variants. The reader's choice stays
  // while they move around the site and is kept in the address (?lang=) for sharing.
  const [params, setParams] = useSearchParams();
  const [language, setLanguage] = useState<string | null>(params.get("lang"));
  const variants = useQuery({ queryKey: ["site-variants", site], queryFn: () => api.siteVariants(site), retry: false });
  const languages = variants.data?.items ?? [];
  const chosen = languages.find((v) => v.language === language && !v.published) ? language : null;
  const source = useMemo(() => siteSource(site, chosen), [site, chosen]);
  const switchTo = (next: string) => {
    const published = languages.find((v) => v.published)?.language;
    setLanguage(next === published ? null : next);
    const merged = new URLSearchParams(params);
    if (next === published) merged.delete("lang");
    else merged.set("lang", next);
    merged.delete("symbol"); // definitions are per language; files, lines and pages carry over
    setParams(merged, { replace: true });
  };
  const base = fixed ? "" : `/sites/${site}`;
  const info = useQuery({ queryKey: ["site", site], queryFn: () => api.site(site), retry: false });
  const canonical = info.data?.address;
  useEffect(() => {
    // An owner renamed since the link was made: move to where the site lives now, keeping the rest.
    if (!fixed && canonical && canonical !== `${owner}/${project}`) {
      const [newOwner = owner, newProject = project] = canonical.split("/");
      const rest = location.pathname.slice(`/sites/${site}`.length);
      void navigate(`/sites/${sitePath(newOwner, newProject)}${rest}${location.search}${location.hash}`, { replace: true });
    }
  }, [fixed, canonical, owner, project, site, location, navigate]);
  useEffect(() => {
    if (fixed && info.data?.project) document.title = info.data.project; // its own domain: the tab names the site
  }, [fixed, info.data?.project]);
  const tab = ({ isActive }: { isActive: boolean }) =>
    cn(
      "-mb-px border-b-2 px-1 pb-2.5 text-[13px] font-medium transition-colors duration-150",
      isActive ? "border-primary text-foreground" : "border-transparent text-muted hover:text-foreground",
    );

  if (info.error) {
    return (
      <section aria-labelledby="site-title" className="mx-auto mt-16 max-w-md text-center">
        <h1 id="site-title" className="text-[22px] leading-8 font-semibold">Site not found</h1>
        <p className="mt-2 text-muted">
          {info.error instanceof ApiError && info.error.status === 404
            ? "This site does not exist, is no longer published, or is private to its workspace."
            : "The site could not be loaded."}
        </p>
      </section>
    );
  }
  return (
    <section aria-labelledby="site-title" className="reading rounded-[var(--radius-overlay)] bg-background px-4 pb-8 sm:px-6">
      <PageHeader
        title={<span id="site-title">{info.data?.project ?? "Loading…"}</span>}
        meta={
          info.data ? (
            <>
              <span className="flex items-center gap-1.5 font-mono text-[13px]">
                <FolderGit2 aria-hidden="true" className="size-4" />
                {info.data.repository}
              </span>
              <span className="font-mono text-[13px]">{info.data.commit_sha.slice(0, 12)}</span>
              {info.data.license ? (
                <span className="flex items-center gap-1.5 text-[13px]">
                  <Scale aria-hidden="true" className="size-4" />
                  {info.data.license.file_id ? (
                    <Link
                      to={`${base}/code?file=${encodeURIComponent(info.data.license.file_id)}`}
                      className="underline-offset-2 hover:underline"
                    >
                      {info.data.license.spdx_id} license
                    </Link>
                  ) : (
                    <span>{info.data.license.spdx_id} license</span>
                  )}
                </span>
              ) : null}
              {info.data.visibility === "public" ? (
                <Badge tone="primary" icon={<Globe aria-hidden="true" />}>public</Badge>
              ) : (
                <Badge icon={<Lock aria-hidden="true" />}>private to its workspace</Badge>
              )}
              <span className="text-[13px]">
                {info.data.generated ? "AI-generated explanations; check the cited source" : "Explanations derived from source only"}
              </span>
              {languages.length > 1 ? (
                <label className="flex items-center gap-2 text-[14px]">
                  Language
                  <select
                    className="field h-8 py-0"
                    value={chosen ?? languages.find((v) => v.published)?.language ?? ""}
                    onChange={(e) => switchTo(e.target.value)}
                  >
                    {languages.map((v) => (
                      <option key={v.language} value={v.language} lang={v.language}>
                        {LANGUAGES[v.language] ?? v.language}
                      </option>
                    ))}
                  </select>
                </label>
              ) : null}
            </>
          ) : null
        }
      />
      <nav aria-label="Site sections" className="flex flex-wrap gap-6 border-b border-border">
        {info.data?.generated ? <NavLink end to={base || "/"} className={tab}>Guide</NavLink> : null}
        <NavLink to={`${base}/code`} className={tab}>Code</NavLink>
        <NavLink to={`${base}/search`} className={tab}>Search</NavLink>
      </nav>
      {info.data ? <Outlet key={source.key} context={{ source, base } satisfies SiteContext} /> : null}
    </section>
  );
}

export function SiteGuide() {
  const { source, base } = useSite();
  return <GuidePanel source={source} base={base} />;
}

export function SiteCode() {
  const { source, base } = useSite();
  return <CodeViewer source={source} base={base} />;
}

export function SiteSearch() {
  const { source, base } = useSite();
  return <SearchPanel source={source} base={base} />;
}

/** A pre-0039 address, /sites/<slug>: leads to the site's /sites/<owner>/<project> while the alias lasts. */
export function LegacySiteRedirect() {
  const { alias = "" } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const found = useQuery({ queryKey: ["site-alias", alias], queryFn: () => api.siteAlias(alias), retry: false });
  useEffect(() => {
    if (found.data) {
      const rest = location.pathname.slice(`/sites/${encodeURIComponent(alias)}`.length);
      void navigate(`/sites/${sitePath(found.data.owner, found.data.project)}${rest}${location.search}${location.hash}`, {
        replace: true,
      });
    }
  }, [found.data, alias, location, navigate]);
  if (found.isError) {
    return (
      <section aria-labelledby="site-title" className="mx-auto mt-16 max-w-md text-center">
        <h1 id="site-title" className="text-[22px] leading-8 font-semibold">Site not found</h1>
        <p className="mt-2 text-muted">Sites now live at /sites/&lt;owner&gt;/&lt;project&gt;. This old address leads nowhere.</p>
      </section>
    );
  }
  return (
    <p role="status" className="mt-16 text-center text-muted">
      Finding the site…
    </p>
  );
}
