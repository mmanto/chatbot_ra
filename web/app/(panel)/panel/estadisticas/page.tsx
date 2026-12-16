"use client";

import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";

import { getEstadisticas, listNegocios } from "@/lib/api";
import { EstadisticasContenido } from "@/components/estadisticas-contenido";

const SELECT_CLASS =
  "flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm transition-colors focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-50";

const MESES = Array.from({ length: 12 }, (_, i) => i + 1);

export default function EstadisticasPage() {
  const [negocioId, setNegocioId] = useState("");
  const [anio, setAnio] = useState<number | "">("");
  const [mes, setMes] = useState<number | "">("");

  const { data: negocios, isLoading: cargandoNegocios } = useQuery({
    queryKey: ["negocios"],
    queryFn: listNegocios,
  });

  useEffect(() => {
    if (!negocioId && negocios && negocios.length > 0) {
      setNegocioId(negocios[0].id);
    }
  }, [negocioId, negocios]);

  const {
    data,
    isLoading: cargandoEstadisticas,
    isError,
    error,
  } = useQuery({
    queryKey: ["estadisticas", negocioId, anio, mes],
    queryFn: () =>
      getEstadisticas(negocioId, {
        anio: anio || undefined,
        mes: mes || undefined,
      }),
    enabled: Boolean(negocioId),
  });

  function cambiarAnio(valor: string) {
    setAnio(valor === "" ? "" : Number(valor));
    setMes("");
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Estadísticas</h1>
        <p className="text-sm text-muted-foreground">
          Contactos y opciones elegidas por los ciudadanos.
        </p>
      </div>

      <div className="grid gap-3 rounded-xl border bg-card p-4 sm:grid-cols-3">
        <div className="space-y-1.5">
          <label htmlFor="negocio" className="text-sm font-medium leading-none">
            Negocio
          </label>
          <select
            id="negocio"
            className={SELECT_CLASS}
            value={negocioId}
            onChange={(e) => {
              setNegocioId(e.target.value);
              setAnio("");
              setMes("");
            }}
            disabled={cargandoNegocios}
          >
            {cargandoNegocios ? (
              <option value="">Cargando…</option>
            ) : negocios && negocios.length > 0 ? (
              negocios.map((n) => (
                <option key={n.id} value={n.id}>
                  {n.nombre}
                </option>
              ))
            ) : (
              <option value="">Sin negocios</option>
            )}
          </select>
        </div>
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

      {!negocioId && !cargandoNegocios ? (
        <p className="text-sm text-muted-foreground">
          Todavía no hay negocios para mostrar.
        </p>
      ) : cargandoEstadisticas ? (
        <p className="text-sm text-muted-foreground">Cargando…</p>
      ) : isError ? (
        <p className="text-sm text-destructive">
          {error instanceof Error ? error.message : "No se pudieron cargar las estadísticas."}
        </p>
      ) : data ? (
        <EstadisticasContenido data={data} />
      ) : null}
    </div>
  );
}
