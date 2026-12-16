import type { Estadisticas } from "@/lib/api";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

function formatFecha(iso: string) {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  return d.toLocaleString("es-AR", {
    dateStyle: "short",
    timeStyle: "short",
  });
}

export function EstadisticasContenido({ data }: { data: Estadisticas }) {
  return (
    <>
      <div className="grid gap-3 sm:grid-cols-2">
        <div className="rounded-xl border bg-card p-4">
          <p className="text-sm text-muted-foreground">Total contactos</p>
          <p className="text-2xl font-semibold">{data.total_contactos}</p>
        </div>
        <div className="rounded-xl border bg-card p-4">
          <p className="text-sm text-muted-foreground">Total ciudadanos</p>
          <p className="text-2xl font-semibold">{data.total_ciudadanos}</p>
        </div>
      </div>

      <div className="rounded-xl border bg-card">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Año</TableHead>
              <TableHead className="text-right">Contactos</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {data.por_anio.length === 0 ? (
              <TableRow>
                <TableCell colSpan={2} className="py-6 text-center text-muted-foreground">
                  Sin contactos
                </TableCell>
              </TableRow>
            ) : (
              data.por_anio.map((fila) => (
                <TableRow key={fila.anio}>
                  <TableCell>{fila.anio}</TableCell>
                  <TableCell className="text-right">{fila.cantidad}</TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      <div className="rounded-xl border bg-card">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Mes</TableHead>
              <TableHead className="text-right">Contactos</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {data.por_mes.length === 0 ? (
              <TableRow>
                <TableCell colSpan={2} className="py-6 text-center text-muted-foreground">
                  Sin contactos
                </TableCell>
              </TableRow>
            ) : (
              data.por_mes.map((fila) => (
                <TableRow key={`${fila.anio}-${fila.mes}`}>
                  <TableCell>
                    {String(fila.mes).padStart(2, "0")}/{fila.anio}
                  </TableCell>
                  <TableCell className="text-right">{fila.cantidad}</TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      <div className="rounded-xl border bg-card">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Nombre</TableHead>
              <TableHead>Apellido</TableHead>
              <TableHead>DNI</TableHead>
              <TableHead className="text-right">Contactos</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {data.por_ciudadano.length === 0 ? (
              <TableRow>
                <TableCell colSpan={4} className="py-6 text-center text-muted-foreground">
                  Sin contactos
                </TableCell>
              </TableRow>
            ) : (
              data.por_ciudadano.map((fila) => (
                <TableRow key={fila.dni}>
                  <TableCell>{fila.nombre}</TableCell>
                  <TableCell>{fila.apellido}</TableCell>
                  <TableCell>{fila.dni}</TableCell>
                  <TableCell className="text-right">{fila.cantidad_contactos}</TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      <div className="rounded-xl border bg-card">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Opción</TableHead>
              <TableHead className="text-right">Cantidad</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {data.por_opcion.length === 0 ? (
              <TableRow>
                <TableCell colSpan={2} className="py-6 text-center text-muted-foreground">
                  Sin opciones elegidas
                </TableCell>
              </TableRow>
            ) : (
              data.por_opcion.map((fila) => (
                <TableRow key={fila.opcion}>
                  <TableCell>{fila.opcion}</TableCell>
                  <TableCell className="text-right">{fila.cantidad}</TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      <div className="rounded-xl border bg-card">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Fecha</TableHead>
              <TableHead>Nombre</TableHead>
              <TableHead>Apellido</TableHead>
              <TableHead>DNI</TableHead>
              <TableHead>Opciones elegidas</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {data.ciudadanos.length === 0 ? (
              <TableRow>
                <TableCell colSpan={5} className="py-6 text-center text-muted-foreground">
                  Sin contactos
                </TableCell>
              </TableRow>
            ) : (
              data.ciudadanos.map((c, i) => (
                <TableRow key={`${c.dni}-${c.created_at}-${i}`}>
                  <TableCell>{formatFecha(c.created_at)}</TableCell>
                  <TableCell>{c.nombre}</TableCell>
                  <TableCell>{c.apellido}</TableCell>
                  <TableCell>{c.dni}</TableCell>
                  <TableCell>{c.opciones.length > 0 ? c.opciones.join(", ") : "—"}</TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>
    </>
  );
}
