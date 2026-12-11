import React, { useEffect, useState } from "react";
import { Layers, Search, Sparkles } from "lucide-react";
import { apiRequest } from "../lib/api";
import { AlertBanner, LoadingState, PageHeader, StatusBadge } from "../components/UiPrimitives";

interface ServiceItem {
  name: string;
  description: string;
}
interface ServiceCategory {
  code: string;
  name: string;
  services: ServiceItem[];
}
interface ServiceDivision {
  id: string;
  number: number;
  name: string;
  color: string;
  scope: string;
  categories: ServiceCategory[];
}
interface CatalogResponse {
  total_divisions: number;
  total_categories: number;
  total_services: number;
  divisions: ServiceDivision[];
}
interface Recommendation {
  division: string;
  category_code: string;
  service_name: string;
  priority: string;
  rationale: string;
}

export const ServicesPage: React.FC = () => {
  const [catalog, setCatalog] = useState<CatalogResponse | null>(null);
  const [activeDivision, setActiveDivision] = useState<string>("all");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Prospect Service Recommender state
  const [companyName, setCompanyName] = useState("");
  const [websiteUrl, setWebsiteUrl] = useState("");
  const [industry, setIndustry] = useState("E-Commerce / D2C");
  const [requirements, setRequirements] = useState(
    "Need AI chatbot & WhatsApp automation, higher Shopify conversion rate, and SEO/GEO visibility"
  );
  const [recommending, setRecommending] = useState(false);
  const [recs, setRecs] = useState<Recommendation[] | null>(null);
  const [recMeta, setRecMeta] = useState<{ company: string; verification: string } | null>(null);

  useEffect(() => {
    apiRequest<CatalogResponse>("/api/services")
      .then(setCatalog)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load CANVASA catalogue"))
      .finally(() => setLoading(false));
  }, []);

  const runRecommender = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!companyName.trim()) return;
    setError(null);
    setRecommending(true);
    try {
      const res = await apiRequest<{
        company_name: string;
        website_verification: string;
        recommendations: Recommendation[];
      }>("/api/services/recommend", {
        method: "POST",
        body: JSON.stringify({
          company_name: companyName.trim(),
          website_url: websiteUrl.trim() || undefined,
          industry: industry.trim(),
          business_requirements: requirements.trim(),
        }),
      });
      setRecs(res.recommendations);
      setRecMeta({ company: res.company_name, verification: res.website_verification });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Recommendation failed");
    } finally {
      setRecommending(false);
    }
  };

  if (loading) return <LoadingState label="Loading CANVASA Services Catalogue..." />;
  if (error && !catalog) return <AlertBanner type="error" message={error} />;
  if (!catalog) return null;

  const q = search.trim().toLowerCase();
  const visibleDivisions = catalog.divisions
    .filter((d) => activeDivision === "all" || d.id === activeDivision)
    .map((d) => {
      if (!q) return d;
      const cats = d.categories
        .map((cat) => ({
          ...cat,
          services: cat.services.filter(
            (s) =>
              s.name.toLowerCase().includes(q) ||
              s.description.toLowerCase().includes(q) ||
              cat.name.toLowerCase().includes(q) ||
              cat.code.includes(q)
          ),
        }))
        .filter((cat) => cat.services.length > 0);
      return { ...d, categories: cats };
    })
    .filter((d) => d.categories.length > 0);

  return (
    <div className="space-y-6">
      <PageHeader
        stage="CANVASA Integrated Service Portfolio"
        title="CANVASA Services Catalogue & AI Recommender"
        subtitle={`All ${catalog.total_divisions} CANVASA divisions, ${catalog.total_categories} categories, and ${catalog.total_services} services integrated into M.A.R.C.8 prospect analysis and outreach matching.`}
      />

      {error && <AlertBanner type="error" message={error} />}

      {/* AI Prospect-to-CANVASA Service Recommender */}
      <form
        onSubmit={runRecommender}
        className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
      >
        <div className="mb-3 flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-marc-magenta" />
          <h2 className="text-sm font-bold uppercase tracking-wide text-navy-900">
            Intelligent Prospect Analysis &amp; CANVASA Service Recommender
          </h2>
        </div>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
          <input
            required
            value={companyName}
            onChange={(e) => setCompanyName(e.target.value)}
            placeholder="Prospect Company Name *"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-marc-cyan focus:outline-none"
          />
          <input
            value={websiteUrl}
            onChange={(e) => setWebsiteUrl(e.target.value)}
            placeholder="Prospect Website URL (optional live scan)"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-marc-cyan focus:outline-none"
          />
          <input
            value={industry}
            onChange={(e) => setIndustry(e.target.value)}
            placeholder="Industry (e.g., E-Commerce, B2B SaaS, Real Estate)"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-marc-cyan focus:outline-none"
          />
          <textarea
            rows={2}
            value={requirements}
            onChange={(e) => setRequirements(e.target.value)}
            placeholder="Describe prospect business requirements, growth goals, or operational bottlenecks..."
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-marc-cyan focus:outline-none md:col-span-2"
          />
          <div className="flex items-end">
            <button
              type="submit"
              disabled={recommending}
              className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-navy-900 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-navy-800 disabled:opacity-60"
            >
              <Sparkles className="h-4 w-4 text-marc-yellow" />
              {recommending ? "Analyzing Prospect..." : "Recommend CANVASA Services"}
            </button>
          </div>
        </div>

        {recs && recMeta && (
          <div className="mt-4 border-t border-slate-100 pt-4">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <div className="text-xs font-bold uppercase text-navy-900">
                Recommended CANVASA Services for {recMeta.company}
              </div>
              <StatusBadge status={recMeta.verification} />
            </div>
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
              {recs.map((r, idx) => (
                <div
                  key={`${r.category_code}-${idx}`}
                  className="rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-xs"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-bold text-marc-cyan">
                      {r.division} · {r.category_code}
                    </span>
                    <StatusBadge status={r.priority === "high" ? "qualified" : "warm"} />
                  </div>
                  <div className="mt-1 text-sm font-bold text-navy-900">{r.service_name}</div>
                  <p className="mt-1 text-slate-600">{r.rationale}</p>
                </div>
              ))}
            </div>
          </div>
        )}
      </form>

      {/* Division Filter Tabs + Search */}
      <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setActiveDivision("all")}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
              activeDivision === "all"
                ? "bg-navy-900 text-white"
                : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
            }`}
          >
            All 4 Divisions ({catalog.total_services})
          </button>
          {catalog.divisions.map((d) => (
            <button
              key={d.id}
              type="button"
              onClick={() => setActiveDivision(d.id)}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                activeDivision === d.id
                  ? "bg-marc-cyan text-white"
                  : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              {d.number}. {d.name}
            </button>
          ))}
        </div>

        <div className="relative w-full lg:w-72">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search CANVASA services..."
            className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm focus:border-marc-cyan focus:outline-none"
          />
        </div>
      </div>

      {/* Divisions & Full Portfolio */}
      <div className="space-y-6">
        {visibleDivisions.map((div) => (
          <div key={div.id} className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
            <div
              className="flex flex-wrap items-center justify-between gap-2 px-5 py-4 text-white"
              style={{ backgroundColor: div.color === "#FBC02D" ? "#0B1933" : div.color }}
            >
              <div className="flex items-center gap-2.5">
                <Layers className="h-5 w-5" style={{ color: div.color === "#FBC02D" ? "#FBC02D" : "#FFFFFF" }} />
                <div>
                  <h2 className="text-base font-bold">
                    Division {div.number}: {div.name}
                  </h2>
                  <p className="text-xs opacity-90">{div.scope}</p>
                </div>
              </div>
              <span className="rounded-full bg-white/15 px-3 py-1 text-xs font-semibold">
                {div.categories.length} Categories
              </span>
            </div>

            <div className="grid grid-cols-1 gap-4 p-5 md:grid-cols-2">
              {div.categories.map((cat) => (
                <div key={cat.code} className="rounded-lg border border-slate-200 bg-slate-50/70 p-4">
                  <div className="mb-2 flex items-center gap-2">
                    <span className="rounded bg-marc-cyan/10 px-2 py-0.5 text-xs font-bold text-marc-cyan">
                      {cat.code}
                    </span>
                    <h3 className="text-sm font-bold text-navy-900">{cat.name}</h3>
                  </div>
                  <ul className="space-y-2 text-xs">
                    {cat.services.map((svc) => (
                      <li key={svc.name} className="rounded bg-white p-2.5 shadow-2xs">
                        <div className="font-semibold text-navy-900">{svc.name}</div>
                        <div className="mt-0.5 text-slate-600">{svc.description}</div>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
