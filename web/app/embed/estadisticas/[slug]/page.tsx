"use client";

import { Suspense, useState } from "react";
import { useParams, useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";

import { ApiError, getEstadisticasPublicas } from "@/lib/api";
import { EstadisticasContenido } from "@/components/estadisticas-contenido";

const SELECT_CLASS =
  "flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm transition-colors focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-50";

const MESES = Array.from({ length: 12 }, (_, i) => i + 1);

function EmbedEstadisticasContenido() {
  const params = useParams<{ slug: string }>();
  const searchParams = useSearchParams();
  const slug = params.slug;
  const apiKey = searchParams.get("api_key") ?? "";

  const [anio, setAnio] = useState<number | "">("");
  const [mes, setMes] = useState<number | "">("");

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["estadisticas-publicas", slug, apiKey, anio, mes],
    queryFn: () =>
      getEstadisticasPublicas(slug, apiKey, {
        anio: anio || undefined,
        mes: mes || undefined,
      }),
    enabled: Boolean(slug && apiKey),
    retry: false,
  });

  function cambiarAnio(valor: string) {
    setAnio(valor === "" ? "" : Number(valor));
    setMes("");
  }

  if (!apiKey) {
    return (
      <div className="mx-auto max-w-5xl p-4">
        <p className="text-sm text-muted-foreground">
          Falta el parámetro <code>api_key</code> en la URL.
        </p>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-5xl space-y-4 p-4">
      <div>
        <h1 className="text-xl font-semibold tracking-tight">Estadísticas</h1>
        <p className="text-sm text-muted-foreground">
          Contactos y opciones elegidas por los ciudadanos.
        </p>
      </div>

      <div className="grid gap-3 rounded-xl border bg-card p-4 sm:grid-cols-2">
        <div className="space-y-1.5">
          <label htmlFor="anio" className="text-sm font-medium leading-none">
            Año
          </label>
          <select
            id="anio"
            className={SELECT_CLASS}
            value={anio}
            onChange={(e) => cambiarAnio(e.target.value)}
            disabled={!data}
          >
            <option value="">Todos</option>
            {(data?.anios_disponibles ?? []).map((a) => (
              <option key={a} value={a}>
                {a}
              </option>
            ))}
          </select>
        </div>
        <div className="space-y-1.5">
          <label htmlFor="mes" className="text-sm font-medium leading-none">
            Mes
          </label>
          <select
            id="mes"
            className={SELECT_CLASS}
            value={mes}
            onChange={(e) => setMes(e.target.value === "" ? "" : Number(e.target.value))}
            disabled={anio === ""}
          >
            <option value="">Todos</option>
            {MESES.map((m) => (
              <option key={m} value={m}>
                {String(m).padStart(2, "0")}
              </option>
            ))}
          </select>
        </div>
      </div>

      {isLoading ? (
        <p className="text-sm text-muted-foreground">Cargando…</p>
      ) : isError ? (
        <p className="text-sm text-destructive">
          {error instanceof ApiError && error.status === 401
            ? "API key inválida o ausente."
            : error instanceof Error
              ? error.message
              : "No se pudieron cargar las estadísticas."}
        </p>
      ) : data ? (
        <EstadisticasContenido data={data} />
      ) : null}
    </div>
  );
}

export default function EmbedEstadisticasPage() {
  return (
    <Suspense
      fallback={
        <div className="mx-auto max-w-5xl p-4">
          <p className="text-sm text-muted-foreground">Cargando…</p>
        </div>
      }
    >
      <EmbedEstadisticasContenido />
    </Suspense>
  );
}
