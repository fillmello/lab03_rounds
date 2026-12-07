import { useState } from "react";
import { apiRequest, errorText } from "./api";

export function useRegistration(path: string) {
  const [message, setMessage] = useState("");
  const [error, setError] = useState(false);

  async function register(payload: object, form: HTMLFormElement) {
    try {
      const created = await apiRequest<{ id: number }>(path, {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setError(false);
      setMessage(`Cadastro realizado. Seu ID é ${created.id}.`);
      form.reset();
    } catch (reason) {
      setError(true);
      setMessage(errorText(reason, "Não foi possível concluir o cadastro."));
    }
  }

  return { message, error, register };
}
