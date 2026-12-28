# Desempenho e frequência dos meus alunos

Eu precisava enxergar duas coisas sem depender só da memória: se a nota de
cada aluno está melhorando ou caindo em cada disciplina, e quem está faltando
demais antes de o problema virar abandono.

Esta ferramenta lê direto a minha planilha do Excel, ou dois arquivos CSV, no
meu computador e gera um relatório em Markdown. Nenhum dado de aluno sai da
máquina, e dado real nunca vai para o GitHub. Os exemplos da pasta
`exemplos/` são fictícios.

## O que o relatório mostra

- Média, última nota e tendência por aluno e disciplina: melhorando, estável
  ou caindo, comparando a primeira metade das avaliações com a segunda.
- Alerta quando o aluno falta mais de uma vez na mesma semana.
- Alerta quando o aluno falta mais de duas vezes no mesmo mês.
- Lista de quem precisa de atenção: média abaixo de 6 ou tendência caindo.

## Por que não fiz simplesmente no Excel?

No Excel daria para fazer, e para digitar nota ele continua mais confortável.
O problema aparece depois: fórmula copiada errada, aba duplicada, alerta de
falta por semana e por mês montado na mão e relatório refeito a cada bimestre.
Planilha boa vira arquivo que só o dono entende.

Aqui eu separo as duas coisas. O registro pode continuar numa planilha, que é
onde lançar nota e chamada é rápido. A análise fica em código: a regra de
tendência e os limites de falta estão escritos uma vez, testados, e geram o
mesmo relatório para qualquer turma, sem depender de fórmula escondida em
célula. Se a regra mudar, muda num lugar só e o histórico fica no Git.

Tem outro motivo, de professor de Desenvolvimento de Sistemas: a ferramenta
vira material de aula. O aluno vê dado virando relatório, regra virando código
e teste conferindo se a regra continua certa. No Excel isso ficaria invisível.

## Como registrar

Na planilha do Excel, duas abas chamadas `Notas` e `Frequencia`, com os
mesmos cabeçalhos dos CSVs abaixo. Data pode ficar como data do Excel mesmo,
que a ferramenta converte. A leitura usa só a biblioteca padrão do Python,
sem instalar nada: um arquivo `.xlsx` é um zip de XML, e eu leio esse XML
direto em vez de obrigar professor e aluno a instalar biblioteca.

Ou em CSV. Notas, em `notas.csv`:

```csv
aluno_id,aluno,disciplina,data,avaliacao,nota
A001,Aluno Exemplo,Lógica,2027-02-10,Prova 1,7.5
```

Frequência, em `frequencia.csv`:

```csv
aluno_id,aluno,disciplina,data,presente
A001,Aluno Exemplo,Lógica,2027-02-10,sim
```

## Como rodar

Com a planilha:

```bash
python3 desempenho.py --planilha exemplos/planilha-exemplo.xlsx --saida relatorio.md
```

Ou com CSV:

```bash
python3 desempenho.py --notas exemplos/notas.csv --frequencia exemplos/frequencia.csv --saida relatorio.md
```

## Testes

```bash
python3 -m unittest discover -s testes -v
```

## Limites que eu reconheço

- Tendência com poucas avaliações é só um sinal, não um diagnóstico. Com menos
  de três notas, o relatório diz que os dados são insuficientes.
- Falta tem motivo, e o alerta serve para eu conversar com o aluno, não para
  punir automaticamente.
- A planilha precisa das abas `Notas` e `Frequencia` com os cabeçalhos
  combinados. Planilha com outro formato precisa de adaptação antes.
- A próxima evolução que faz sentido é gerar gráfico por disciplina.
