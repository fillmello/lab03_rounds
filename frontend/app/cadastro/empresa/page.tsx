"use client";

import Link from "next/link";
import { FormEvent } from "react";
import { Field } from "../../../components/painel/Field";
import { useRegistration } from "../../../lib/useRegistration";

export default function CompanyRegistrationPage() {
  const { message, error, register } = useRegistration("/empresas");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formElement = event.currentTarget; // currentTarget vira null depois de um await
    const payload = Object.fromEntries(new FormData(formElement));
    payload.cnpj = String(payload.cnpj).replace(/\D/g, "");
    await register(payload, formElement);
  }

  return (
    <div className="form-page narrow-page">
      <div className="page-heading">
        <span className="eyebrow">Parceria</span>
        <h1>Traga sua empresa para a comunidade</h1>
        <p>Ofereça vantagens para alunos e faça parte dessa rede.</p>
      </div>
      <section className="panel">
        <form className="form-stack" onSubmit={submit}>
          <Field label="Nome da empresa" name="nome" />
          <Field label="CNPJ" name="cnpj" />
          <Field label="E-mail" name="email" type="email" />
          <Field label="Login" name="login" />
          <Field
            label="Senha (mínimo 8 caracteres)"
            name="senha"
            type="password"
            minLength={8}
            maxLength={128}
            autoComplete="new-password"
          />
          <button type="submit">Cadastrar empresa</button>
        </form>
        <p className={`form-message ${error ? "error" : ""}`}>{message}</p>
        <Link href="/login" className="back-link">Voltar para o login</Link>
      </section>
    </div>
  );
}
