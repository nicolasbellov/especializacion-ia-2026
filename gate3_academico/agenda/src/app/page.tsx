import { redirect } from "next/navigation";

// Edicion academica: la raiz lleva a la agenda del negocio ficticio de la demostracion.
// (En Booking Core la raiz muestra el sitio del comercio segun el dominio; aqui no hay dominios.)
export default function Home() {
  redirect("/book/barberia-demo");
}
