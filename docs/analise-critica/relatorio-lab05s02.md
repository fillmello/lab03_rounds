# Relatório de Análise Crítica — Lab05S02 (Release 3)

| | |
|---|---|
| **Grupo analista** | Filipe Melo |
| **Grupo analisado** | Arthur Drumond (Arthur Drumond e Henrique Najar) |
| **Projeto** | Moeda Estudantil ("Moeda+") |
| **Repositório analisado** | https://github.com/arthurdrumond/lab03-projeto-de-moeda-estudantil |
| **Aplicação publicada** | https://lab03-projeto-de-moeda-estudantil.vercel.app (frontend) + backend no Render |
| **Commit analisado** | `991f959` — *docs: documentos de contribuicao* (30/11/2026) |
| **Data da análise** | 07/12/2026 |

---

## 1. Resumo

O projeto implementa todos os fluxos centrais do enunciado: login dos três perfis, cadastro de aluno e de empresa, envio de moedas, extrato, catálogo e resgate de vantagens com cupom, QR Code e e-mail. Também está publicado em produção, com o frontend na Vercel e o backend em Docker no Render, usando PostgreSQL.

Os pontos fortes são a **documentação**: o README é extenso, há diagramas UML completos e histórias de usuário. Também se destaca a **infraestrutura como código** (`render.yaml`, `Dockerfile`, `vercel.json`).

Os pontos mais fracos são:

- **segurança:** a API devolve senhas em JSON e não tem autorização;
- **testes automatizados:** praticamente inexistentes;
- **consistência:** há divergências entre a documentação e o código e duas estratégias de tratamento de erro.

Também encontramos um **bug** no cadastro de alunos associados só a uma empresa parceira (seção 5.2).

Contribuímos com **três refatorações**, cada uma em um Pull Request próprio (seção 6).

---

## 2. Configuração do ambiente a partir do zero

Seguimos o README como se fôssemos novos integrantes do grupo.

| Etapa | Resultado | Observação |
|---|---|---|
| `git clone` | OK | 73 commits, 9 branches remotas. |
| Frontend: `npm ci` + `npm run build` | OK | Build do Vite 6.4.5 em cerca de 2 s, sem avisos. |
| Backend: `./mvnw package` e execução | OK | Maven Wrapper incluído; não é preciso instalar o Maven. O jar sobe em cerca de 7,6 s com H2, e `GET /alunos` e `GET /vantagens` respondem 200. |
| Banco de dados | [OK] Simples | H2 em arquivo (`./data/demo`), criado automaticamente; a pasta `/data` está no `.gitignore`. |
| Dados iniciais | [OK] Muito bom | Seed idempotente com instituições, professores, empresa e vantagens. As credenciais estão documentadas no README. |
| E-mail | [Atenção] Parcial | Sem `MAIL_PASSWORD`, o envio falha "silenciosamente": cai em um *fallback* que só imprime no console. Isso funciona para desenvolvimento, mas não está claro no README. |

> **Validado em 07/12/2026:** build e execução do commit `991f959` com JDK 27 (o `pom.xml` compila para Java 21). Com o JDK 11, que era o padrão da nossa máquina, o build falha: é preciso um JDK 21 ou superior.

### Problemas encontrados na configuração

1. **A versão do Java e do Spring Boot no README não bate com o código.** O README pede *JDK 25* e cita *Spring Boot 4.1.1*. Porém o `pom.xml` usa **Spring Boot 3.2.5** com `java.version` **21**, e o `Dockerfile` usa `eclipse-temurin-21`. O histórico mostra a troca de versão: *"Upgrade Java version from 21 to 25 in pom.xml"* e, depois, *"chore: change springboot version to 21"*. Um desenvolvedor novo instalaria o JDK errado. O Spring Boot 3.2 suporta oficialmente até o Java 21.
2. **O `frontend/.env.example` contradiz o próprio comentário.** O comentário diz *"Em desenvolvimento deixe vazio"*, mas o arquivo já traz `VITE_API_URL=https://moeda-estudantil-backend.onrender.com`. Quem fizer `cp .env.example .env` vai desenvolver localmente **contra o banco de produção**.
3. O README é longo e completo, mas descreve tudo em um único arquivo de cerca de 22 KB. Um guia de *Quick start* com 5 comandos no topo agilizaria o primeiro contato.

---

## 3. Arquitetura e tecnologias

### 3.1 Visão geral

```
React 18 + Vite + Tailwind (Vercel)  ──HTTP/JSON──▶  Spring Boot 3.2 (Render, Docker)
                                                        Controller → Service → Repository (Spring Data JPA)
                                                        H2 (local) / PostgreSQL (prod, perfil "prod")
                                                        SMTP Brevo + ZXing (QR Code)
```

### 3.2 Pontos positivos

- **Camadas bem definidas:** `controller`, `service`, `repository`, `model`, `dto`, `config` e `exception`. As regras de negócio ficam nos *services*, não nos controllers.
- **DTOs como `record`** do Java (`AlunoRequest`, `TransferenciaRequest`, `ExtratoResponse` etc.): imutáveis e concisos.
- **Modelagem por herança JPA:** `Transacao` é abstrata e tem `@Inheritance(JOINED)`, com subclasses `CreditoSemestral`, `TransferenciaMoedas` e `ResgateVantagem`. Isso reflete fielmente o diagrama de classes. `Usuario` é uma `@MappedSuperclass` de `Aluno`, `Professor` e `EmpresaParceira`.
- **Injeção por construtor** em todos os serviços, sem `@Autowired` em campos.
- **Perfis do Spring:** `application.properties` (H2) e `application-prod.properties` (PostgreSQL via variáveis `PG*`). Os segredos ficam em variáveis de ambiente.
- **CORS configurável** por variável de ambiente, com suporte a curingas para os *previews* da Vercel.
- **E-mails assíncronos** (`ExecutorService`): a requisição de resgate não espera o SMTP.

### 3.3 Pontos de atenção

| # | Problema | Onde | Impacto |
|---|---|---|---|
| A1 | **Os controllers devolvem entidades JPA**, e não DTOs. `POST /moedas/transferir` retorna `TransferenciaMoedas` e `POST /moedas/resgatar` retorna `ResgateVantagem`. Como `Usuario` tem `getSenha()` público e não há `@JsonIgnore`, o JSON inclui **a senha do aluno e do professor** (`destinatario.senha`, `remetente.senha`). | `MoedaController`, `model/Usuario` | **Alto (segurança).** |
| A2 | **Não há autorização.** O login só devolve os dados do usuário; o frontend guarda o "usuário logado" no `localStorage`. Qualquer cliente HTTP pode chamar `POST /moedas/transferir` com o `professorId` de outra pessoa, ou `POST /moedas/distribuir-semestral` para gerar 1.000 moedas por professor quantas vezes quiser. | Todos os controllers | **Alto.** O README reconhece a ausência de JWT, mas não o risco. |
| A3 | **Senhas em texto puro** no banco, comparadas com `equals`. | `Usuario.autenticar` | Alto |
| A4 | **O login carrega todos os usuários** das três tabelas (`findAll()`) e percorre a lista em memória. | `AuthService.autenticar` | Médio (desempenho). Um `findByLogin` resolveria. |
| A5 | **Duas estratégias de erro.** Os serviços de CRUD usam `ResponseStatusException`, com mensagens sem acento (*"CPF ja cadastrado"*). O `MoedaService` usa `IllegalArgumentException`, com acento, tratada pelo `GlobalExceptionHandler` e com um formato de corpo diferente. | `service/*`, `exception/` | Médio (consistência) |
| A6 | **Frontend legado ainda incluído no backend.** `src/main/resources/static/index.html` (878 linhas, título *"Release 1"*) é servido em `/`, que também é o `healthCheckPath` do Render. | `static/index.html` | Baixo (código morto, confunde) |
| A7 | **Frontend monolítico.** Todo o React (14 componentes) está em `App.jsx`. São 234 linhas, mas 24 delas têm mais de 200 caracteres (a maior tem 1.255), o que torna o código difícil de ler e revisar. | `frontend/src/App.jsx` | Médio (manutenção) |
| A8 | Logs com `System.out.println` em vez do logger do Spring (SLF4J), e `Thread.sleep(10000)` dentro do executor de e-mail como limitador de taxa. | `EmailService` | Baixo |
| A9 | Endpoints de CRUD públicos expõem CPF e RG de todos os alunos (`GET /alunos`). | `AlunoController` | Médio (LGPD) |

### 3.4 Tecnologias: escolhas adequadas?

Sim, para o escopo. Spring Boot + JPA e React + Vite são escolhas comuns e bem suportadas. Destacamos o uso do Render Blueprint, que cria o banco e o serviço já conectados. A dependência ZXing para o QR Code é leve e adequada. A única ressalva é a versão: manter o Spring Boot 3.2.5, cujo suporte OSS já terminou, em vez de um 3.4/3.5, e documentar a versão correta.

---

## 4. Organização do repositório GitHub

| Aspecto | Avaliação |
|---|---|
| **Estrutura de pastas** | [OK] Clara: backend na raiz, `frontend/` separado, `docs/` com `diagramas/`, `diagramas/sequencia/`, `historias-de-usuario.md` e `contribuicao/<pessoa>/<release>/<sprint>.md`. |
| **Documentação** | [OK] Muito boa. O README tem índice, regras de negócio, API, deploy e limitações conhecidas. Há 10 diagramas (casos de uso, classes, componentes, implantação, comunicação, ER) e 8 diagramas de sequência por caso de uso. |
| **Mensagens de commit** | [Atenção] Mistas. Parte segue *Conventional Commits* (`feat:`, `docs:`, `hotfix:`, `chore:`); outra parte é genérica: *"Add files via upload"*, *"Update sprint3.md"*, *"alteracoes realizadas para finalizacao da sprint"*, *"sprint 1 release 3"*. |
| **Branches e PRs** | [Atenção] Houve uso de PRs (#3, #4 e #5 fundidos), mas boa parte dos commits foi direto na `main`. Restam 8 branches remotas antigas, que parecem já integradas (`sprint2`, `feat/crud-empresa-parceira`, `henrique-najar/sprint2` etc.) e poderiam ser apagadas. |
| **Identidade dos autores** | [Atenção] O mesmo integrante aparece com nomes diferentes: *"Henrique Najar"* / *"najarhenrique"* e *"Arthur Drumond"* / *"Arthur Drumond Barbosa Soares"*. Isso atrapalha as estatísticas de contribuição. Um arquivo `.mailmap` resolveria. |
| **Upload pela web** | [Atenção] Os commits *"Add files via upload"* indicam arquivos enviados pela interface do GitHub, sem passar pelo fluxo local. |
| **Contribuições por sprint** | [Atenção] Falta `docs/contribuicao/arthurdrumond/release-2/sprint2.md` (os outros sprints existem). |
| **CI / testes** | [Falta] Não há `.github/workflows`. Os testes se resumem ao `contextLoads()` gerado pelo Spring Initializr. |
| **Boilerplate** | [Atenção] O `pom.xml` mantém `<licenses>`, `<developers>` e `<scm>` vazios do Initializr, e as dependências do ZXing estão com a indentação quebrada. |
| **Segredos** | [OK] A senha SMTP não está no repositório. [Atenção] Porém o `application.properties` traz como padrão o login Brevo e o e-mail pessoal do integrante (`app.mail.from`). |

---

## 5. Qualidade do código e problemas encontrados

### 5.1 Code smells observados (base para as refatorações)

1. **Código duplicado:** `toEndereco` e `toEnderecoDTO` estão copiados de forma idêntica em `AlunoService` e `EmpresaParceiraService` (cerca de 30 linhas cada). O mesmo vale para a escolha do nome do remetente, repetida nos extratos de aluno e de professor. → **Refatorações 1 e 3**
2. **Números e textos mágicos:** `1000`, `"2026/2"`, `"CUPOM-"`, `8` e `Integer.MAX_VALUE` (com o sentido de "saldo ilimitado") aparecem soltos em `MoedaService` e `AuthService`. → **Refatoração 2**
3. **Método longo:** `MoedaService.transferir` tem cerca de 70 linhas e cinco responsabilidades. → **Refatoração 3**
4. **Classe grande:** `MoedaService` concentra transferência, resgate, crédito semestral e três extratos, com sete dependências injetadas.
5. **Responsabilidade repetida no login:** três laços praticamente iguais em `AuthService`.

### 5.2 Bug encontrado: cadastro de aluno associado só a uma empresa

Ao montar um teste de caracterização para as refatorações, executamos `AlunoService.criar` com `instituicaoId = null` e `empresaParceiraId` preenchido. O README permite esse cenário: o aluno escolhe *"uma instituição de ensino ou uma empresa parceira"*.

```
NullPointerException: Cannot invoke "InstituicaoEnsino.getId()" because "<parameter1>" is null
  em InstituicaoEnsinoService.toResponse(...)  ← chamado por AlunoService.toResponse(...)
```

`EmpresaParceiraService.toResponse` verifica `null`, mas `InstituicaoEnsinoService.toResponse` não verifica. Dentro do `@Transactional`, a exceção desfaz a gravação e a API responde **500**. Pela mesma razão, `GET /alunos` e `GET /alunos/{id}` também falhariam se existisse um aluno associado só a uma empresa.

**Correção sugerida** (uma linha, em `InstituicaoEnsinoService.toResponse`):

```java
if (instituicao == null) { return null; }
```

> Esta correção **não** foi incluída nos PRs, porque muda o comportamento do sistema e, pela definição do roteiro, não seria uma refatoração. Sugerimos que o grupo abra uma *issue* e corrija separadamente.

---

## 6. Refatorações realizadas

Cada refatoração foi feita em uma branch própria do nosso fork e enviada em **um commit e um Pull Request** para `arthurdrumond/lab03-projeto-de-moeda-estudantil`.

**Como garantimos que o comportamento não mudou:**

- Escrevemos um roteiro de caracterização com 30 cenários. Ele cobre cadastro e listagem de alunos e empresas, 13 casos de transferência (sucesso e todos os erros), resgate, crédito semestral, os três extratos e o login dos três perfis.
- Executamos o roteiro na `main` e em cada branch. **As saídas foram idênticas** nos três casos.
- Testamos também a fusão das três branches juntas: o Git integrou sem conflitos e as saídas continuaram idênticas.

### Refatoração 1 — Extrair `EnderecoMapper` (Extract Class / Remove Duplication)

- **Branch:** `refactor/extrair-endereco-mapper` · **PR:** [#6](https://github.com/arthurdrumond/lab03-projeto-de-moeda-estudantil/pull/6)
- **Antes:** `AlunoService` e `EmpresaParceiraService` tinham cada um os métodos privados `toEndereco(EnderecoDTO)` e `toEnderecoDTO(Endereco)`, idênticos.
- **Depois:** uma classe `mapper/EnderecoMapper` com `toEntity` e `toDTO` estáticos; os dois serviços chamam o mapper.
- **Ganho:** 66 linhas duplicadas removidas. Uma mudança no endereço passa a ser feita em um só lugar.

```java
// antes (repetido nos dois serviços)
aluno.setEndereco(toEndereco(request.endereco()));
...
private Endereco toEndereco(EnderecoDTO dto) { /* 13 linhas */ }
private EnderecoDTO toEnderecoDTO(Endereco endereco) { /* 13 linhas */ }

// depois
aluno.setEndereco(EnderecoMapper.toEntity(request.endereco()));
```

### Refatoração 2 — Constantes nomeadas (Replace Magic Number with Symbolic Constant)

- **Branch:** `refactor/constantes-moeda-service` · **PR:** [#7](https://github.com/arthurdrumond/lab03-projeto-de-moeda-estudantil/pull/7)
- **Antes:** `prof.setSaldo(prof.getSaldo() + 1000)`, `credito.setValor(1000)`, `credito.setSemestre("2026/2")`, `"CUPOM-" + uuid.substring(0, 8)` e `Integer.MAX_VALUE` como saldo da empresa (no login e no extrato).
- **Depois:** `CREDITO_SEMESTRAL_MOEDAS`, `SEMESTRE_VIGENTE`, `PREFIXO_CUPOM` e `TAMANHO_CODIGO_CUPOM` em `MoedaService`, e `EmpresaParceira.SALDO_ILIMITADO`, compartilhada por `MoedaService` e `AuthService`.
- **Ganho:** as regras de negócio ganham nome, e o valor do crédito, antes repetido, fica em um só lugar. Por ser `static`, a constante na entidade é ignorada pelo JPA e o schema não muda.

### Refatoração 3 — Extrair métodos de `transferir` (Extract Method)

- **Branch:** `refactor/extrair-metodos-transferencia` · **PR:** [#8](https://github.com/arthurdrumond/lab03-projeto-de-moeda-estudantil/pull/8)
- **Antes:** `transferir` com cerca de 70 linhas; o nome do remetente era calculado com o mesmo ternário em dois extratos.
- **Depois:** `transferir` vira um roteiro de cerca de 30 linhas, que chama `validarDadosTransferencia`, `validarRemetenteUnico`, `debitarProfessor`, `buscarEmpresaRemetente` e `criarTransferencia`. Além disso, `nomeRemetente(...)` passa a ser usado pelos dois extratos.
- **Cuidado tomado:** a ordem das validações foi preservada, incluindo a busca do aluno entre as validações. Assim, as mensagens de erro para cada entrada inválida continuam as mesmas.

```java
@Transactional
public TransferenciaMoedas transferir(TransferenciaRequest req) {
    validarDadosTransferencia(req);
    Aluno aluno = alunoRepository.findById(req.alunoId()).orElseThrow(...);
    validarRemetenteUnico(req);
    ...
    if (req.professorId() != null) professor = debitarProfessor(req, aluno);
    else                           empresa   = buscarEmpresaRemetente(req, aluno);
    ...
}
```

---

## 7. Sugestões de melhoria (priorizadas)

| Prioridade | Sugestão |
|---|---|
| Alta | Parar de serializar entidades nos controllers de moeda: devolver um DTO (`TransacaoResponse`) ou, no mínimo, `@JsonIgnore` em `Usuario.getSenha()` (A1). |
| Alta | Corrigir o NPE de aluno associado só a uma empresa (seção 5.2) e criar um teste para esse cenário. |
| Alta | Adotar Spring Security com sessão ou JWT, validando no backend que o `professorId` da transferência é o do usuário autenticado. Proteger `/moedas/distribuir-semestral` (perfil admin ou `@Scheduled`) (A2). |
| Média | Guardar senhas com `BCryptPasswordEncoder` (A3) e trocar o `findAll()` do login por `findByLogin` (A4). |
| Média | Escrever testes de unidade para `MoedaService` (as regras de saldo, instituição e associação com empresa são o coração do sistema) e criar um workflow simples de CI (`mvn test` + `npm run build`). |
| Média | Unificar o tratamento de erros (A5) em um único `@RestControllerAdvice` com um formato de corpo padrão, e padronizar a acentuação. |
| Baixa | Alinhar a versão do Java e do Spring Boot entre README, `pom.xml` e `Dockerfile`; corrigir o `.env.example`. |
| Baixa | Dividir `App.jsx` em `components/` e `pages/`, com linhas formatadas (Prettier); remover `static/index.html` da Release 1 (A6, A7). |
| Baixa | Trocar `System.out` pelo logger (SLF4J); tornar o semestre configurável ou calculado. |
| Baixa | No GitHub: apagar branches já integradas, adicionar `.mailmap`, evitar *upload* pela web e padronizar *Conventional Commits*. |

---

## 8. Conclusão

O grupo entregou um sistema funcional, publicado e muito bem documentado do ponto de vista do domínio, o que facilitou bastante a análise. A arquitetura em camadas é clara e a modelagem de herança das transações é um destaque.

As maiores oportunidades estão em três frentes:

1. **segurança** (senha exposta no JSON, ausência de autorização);
2. **testes automatizados**, que teriam detectado o bug da seção 5.2;
3. **consistência** entre a documentação e o código.

As três refatorações enviadas atacam duplicação, legibilidade e nomes de regras de negócio sem alterar o comportamento. Elas foram verificadas por compilação e por testes de caracterização.

---

*Nota de transparência sobre uso de IA: em conformidade com a política da disciplina, este relatório e as refatorações foram produzidos com apoio do Claude (Anthropic). As análises, o código e as verificações foram revisados pelo grupo antes da entrega.*
