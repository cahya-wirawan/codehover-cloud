import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Clock, TriangleAlert } from "lucide-react";
import { useState } from "react";

import { Badge } from "../../components/ui/badge";
import { Button } from "../../components/ui/button";
import { Field, Input } from "../../components/ui/input";
import { Section } from "../../components/ui/section";
import { ApiError } from "../../lib/api/client";
import { api, type CustomDomain, type DomainState } from "../../lib/api/resources";

const PROBLEMS: Record<NonNullable<CustomDomain["problem"]>, string> = {
  txt_missing: "The TXT record was not found yet. DNS changes can take a while to appear.",
  target_missing: "The domain does not point at the service yet. Add the CNAME record.",
  dns_unavailable: "DNS did not answer. Try again in a few minutes.",
  taken: "Another site already uses this domain.",
};

function Status({ domain }: { domain: CustomDomain }) {
  if (domain.status === "active" && domain.serving)
    return <Badge tone="success" icon={<CheckCircle2 aria-hidden="true" />}>serving the site</Badge>;
  if (domain.status === "active")
    return <Badge tone="primary" icon={<CheckCircle2 aria-hidden="true" />}>verified; serves once the site is public</Badge>;
  if (domain.status === "failing")
    return <Badge tone="warning" icon={<TriangleAlert aria-hidden="true" />}>records missing; still serving for now</Badge>;
  return <Badge icon={<Clock aria-hidden="true" />}>waiting for DNS records</Badge>;
}

function Record({ type, name, value }: { type: string; name: string; value: string }) {
  return (
    <tr className="border-t border-border">
      <td className="py-2 pr-4 font-mono text-[13px]">{type}</td>
      <td className="py-2 pr-4 font-mono text-[13px] break-all">{name}</td>
      <td className="py-2 font-mono text-[13px] break-all">{value}</td>
    </tr>
  );
}

/** A custom domain for the project's public site (T25). Admins choose a subdomain, add a TXT record that
 * proves they control it and a CNAME to the service, then check. Only public sites are served there. */
export function DomainPanel({ projectId }: { projectId: string }) {
  const client = useQueryClient();
  const key = ["project-domain", projectId];
  const state = useQuery({ queryKey: key, queryFn: () => api.projectDomain(projectId), retry: false });
  const [hostname, setHostname] = useState("");
  const update = (next: DomainState) => client.setQueryData(key, next);
  const save = useMutation({ mutationFn: () => api.setProjectDomain(projectId, hostname.trim()), onSuccess: update });
  const verify = useMutation({
    mutationFn: () => api.verifyProjectDomain(projectId),
    onSuccess: update,
    onSettled: () => void client.invalidateQueries({ queryKey: key }),
  });
  const remove = useMutation({
    mutationFn: () => api.removeProjectDomain(projectId),
    onSuccess: () => void client.invalidateQueries({ queryKey: key }),
  });
  if (!state.data?.enabled) return null;
  const domain = state.data.domain;
  const error = save.error ?? verify.error ?? remove.error;
  return (
    <Section
      title="Custom domain"
      description="Serve this project's public site at a subdomain you own, such as docs.example.com. Private sites are never served there."
    >
      {domain ? (
        <div className="flex flex-col gap-4">
          <div className="flex flex-wrap items-center gap-3">
            <span className="font-mono text-[14px]">{domain.hostname}</span>
            <Status domain={domain} />
          </div>
          {domain.status !== "active" ? (
            <div>
              <p className="text-[14px] text-muted">Add these records at your DNS provider, then check them.</p>
              <table className="mt-2 w-full max-w-3xl text-left">
                <thead>
                  <tr className="text-[13px] text-muted">
                    <th className="py-1 pr-4 font-medium">Type</th>
                    <th className="py-1 pr-4 font-medium">Name</th>
                    <th className="py-1 font-medium">Value</th>
                  </tr>
                </thead>
                <tbody>
                  <Record type="TXT" name={domain.txt_name} value={domain.txt_value} />
                  <Record type="CNAME" name={domain.hostname} value={domain.target ?? state.data.target ?? ""} />
                </tbody>
              </table>
            </div>
          ) : null}
          {domain.problem ? (
            <p role="status" className="text-[14px] text-warning">{PROBLEMS[domain.problem]}</p>
          ) : null}
          <div className="flex flex-wrap gap-3">
            <Button onClick={() => verify.mutate()} disabled={verify.isPending}>
              {verify.isPending ? "Checking…" : "Check DNS records"}
            </Button>
            <Button variant="destructive" onClick={() => remove.mutate()} disabled={remove.isPending}>
              Remove domain
            </Button>
          </div>
        </div>
      ) : (
        <form
          className="flex max-w-xl flex-col gap-4 sm:flex-row sm:items-end"
          onSubmit={(event) => {
            event.preventDefault();
            save.mutate();
          }}
        >
          <Field label="Domain" hint="A subdomain, not a top-level domain like example.com." className="flex-1">
            <Input
              required
              maxLength={253}
              placeholder="docs.example.com"
              value={hostname}
              onChange={(e) => setHostname(e.target.value)}
            />
          </Field>
          <Button type="submit" disabled={save.isPending || !hostname.trim()}>
            Add domain
          </Button>
        </form>
      )}
      {error ? (
        <p role="alert" className="mt-3 text-destructive">
          {error instanceof ApiError ? error.message : "That did not work. Try again."}
        </p>
      ) : null}
    </Section>
  );
}
