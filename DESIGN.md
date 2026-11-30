---
name: Rei do Debate
description: Tabela de classificação de debates políticos, com súmula por debate e ficha por debatedor
colors:
  preto: "oklch(17% 0.012 285)"
  preto-2: "oklch(26% 0.012 285)"
  branco: "oklch(99.3% 0.002 285)"
  cinza: "oklch(94% 0.005 285)"
  cinza-2: "oklch(86% 0.008 285)"
  texto-secundario: "oklch(44% 0.014 285)"
  texto-no-preto: "oklch(80% 0.018 285)"
  violeta: "oklch(49% 0.22 298)"
  violeta-claro: "oklch(94.5% 0.035 298)"
  violeta-luz: "oklch(76% 0.15 298)"
typography:
  display:
    fontFamily: "Barlow Condensed, Arial Narrow, sans-serif"
    fontSize: "clamp(2.9rem, 1.6rem + 6vw, 5.5rem)"
    fontWeight: 800
    lineHeight: 0.9
    letterSpacing: "-0.01em"
  section:
    fontFamily: "Barlow Condensed, Arial Narrow, sans-serif"
    fontSize: "1.6rem"
    fontWeight: 800
    lineHeight: 1
  label:
    fontFamily: "Barlow Condensed, Arial Narrow, sans-serif"
    fontSize: "0.85rem"
    fontWeight: 700
    lineHeight: 1
    letterSpacing: "0.06em"
  score:
    fontFamily: "Barlow Condensed, Arial Narrow, sans-serif"
    fontSize: "1.9rem"
    fontWeight: 800
    lineHeight: 1
  body:
    fontFamily: "Barlow, system-ui, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 400
    lineHeight: 1.55
rounded:
  none: "0"
spacing:
  xs: "0.35rem"
  sm: "0.75rem"
  md: "1rem"
  lg: "2rem"
  section: "clamp(2.5rem, 6vw, 4rem)"
components:
  chip-seletor:
    backgroundColor: "{colors.branco}"
    textColor: "{colors.preto}"
    typography: "{typography.label}"
    rounded: "{rounded.none}"
    padding: "0.5rem 0.8rem"
  chip-seletor-ativo:
    backgroundColor: "{colors.preto}"
    textColor: "{colors.branco}"
  placar:
    backgroundColor: "{colors.preto}"
    textColor: "{colors.branco}"
    typography: "{typography.score}"
    padding: "0.3rem 0.75rem"
  tempo:
    backgroundColor: "{colors.preto}"
    textColor: "{colors.branco}"
    typography: "{typography.label}"
    padding: "0.3rem 0.4rem"
  zona-da-coroa:
    backgroundColor: "{colors.violeta}"
    textColor: "{colors.branco}"
---

# Design System: Rei do Debate

## Overview

**Creative North Star: "A tabela do campeonato"**

O site é a página de esportes de um jornal. A classificação vem primeiro, cada debate é uma partida com súmula, e cada debatedor tem uma ficha com a campanha. O visitante chega por um link no celular, vê quem está com a coroa e consegue descer até o trecho exato, com o minuto, que justifica cada nota.

A neutralidade política é regra de marca: nenhuma cor associada a partido ou campo político (vermelho, verde e amarelo, azul tucano). O mundo é preto e branco de jornal, com um único violeta.

**Key Characteristics:**
- Tabela densa de números tabulares, com títulos em condensada caixa-alta.
- Barras pretas sólidas para o cabeçalho, os placares e os minutos.
- Violeta só onde há coroa ou exame: o líder, o vencedor de cada estatística, a melhor categoria, a afirmação falsa, o alerta de revisão.
- Cantos retos em tudo.

## Colors

### Primary
- **Preto** (`preto`): cabeçalho do site, placares, chips de minuto, réguas de seção (3px). É a cor que estrutura a página.
- **Violeta** (`violeta`): zona da coroa e o que está em exame. No fundo preto use `violeta-luz`, e em realces de fundo use `violeta-claro`.

### Neutral
- **Branco** (`branco`) é o chão. **Cinza** e **cinza-2** são fios e trilhos de barra. **Texto secundário** em fundo claro e **texto no preto** em fundo escuro, sempre tingidos do mesmo matiz frio.

### Named Rules
**The One Ink Rule.** O violeta é a única cor. Ele marca liderança ou exame e nunca é decoração.
**The No Party Colors Rule.** Vermelho, verde, amarelo e azul ficam fora da paleta, inclusive para estados como erro ou sucesso.
**The Mark Not Hue Rule.** Estados são marcas: veredito verdadeiro é chip preto sólido, impreciso é contorno, falso é violeta sólido e inverificável é tracejado. Resultados V, E e D seguem a mesma lógica.

## Typography

**Display e rótulos:** Barlow Condensed (600, 700, 800), servida pelo próprio site.
**Texto:** Barlow (400, 600, itálico para citações).

### Hierarchy
- **Display** (800, clamp 2.9 a 5.5rem, caixa-alta): título da página, nome na ficha, placar da súmula.
- **Section** (800, 1.6rem, caixa-alta, régua preta de 3px embaixo): títulos de seção.
- **Score** (800, 1.9rem): notas na tabela. Números sempre tabulares.
- **Label** (700, 0.85rem, tracking 0.06em, caixa-alta): cabeçalhos de tabela, chips, migalhas.
- **Body** (400, 1.0625rem/1.55): justificativas e textos, medida máxima de 66 a 68ch.

### Named Rules
**The Stats Column Rule.** Todo número usa `tabular-nums` e uma casa decimal com vírgula, arredondando 0,05 para cima.

## Layout

Coluna única de até 68rem, com margens de 1rem no celular. A tabela mostra posição, nome, últimos resultados e a nota no celular, e as seis categorias a partir de 900px. O cabeçalho do site fica fixo no topo e, na súmula, o índice de categorias gruda logo abaixo dele. Os espaços são apertados dentro dos grupos e largos entre as seções.

## Elevation & Depth

Não há sombras. A profundidade vem de blocos sólidos (preto, violeta) e de réguas.

## Shapes

Tudo é reto (raio 0), como um jornal. Bordas de 2px para controles e avisos e réguas de 3px para títulos.

## Components

### Seletor de categoria
Linha de chips com contorno preto e rolagem horizontal no celular. O chip ativo é preto sólido. Ao trocar, a tabela se reordena e as linhas deslizam para a nova posição em 520ms (ease-out exponencial), o único movimento do site. Com movimento reduzido, a troca é instantânea.

### Tabela de classificação
A primeira posição é preenchida de violeta (zona da coroa). A coluna da categoria ativa ganha fundo `violeta-claro`.

### Placar
Bloco preto com as duas médias. O vencedor fica em branco (ou `violeta-luz` na súmula) e o perdedor em `texto-no-preto`.

### Estatísticas espelhadas
Cada categoria aparece com as duas notas nas pontas e barras que crescem do centro. A barra do vencedor é violeta e a outra é cinza.

### Minuto
Chip preto com o tempo, que abre o YouTube naquele segundo. No hover fica violeta.

### Aviso da arbitragem
Caixa com borda de 2px que avisa que a checagem de fatos não usou busca na web.

## Do's and Don'ts

### Do:
- **Do** mostrar o trecho e o minuto junto de toda nota.
- **Do** repetir o aviso de checagem sem web onde houver afirmações checadas.
- **Do** usar a linguagem do futebol (tabela, súmula, campanha, lance) nos rótulos.

### Don't:
- **Don't** usar vermelho, verde, amarelo ou azul, nem símbolos de partido.
- **Don't** colocar rótulos ou sobretítulos acima de títulos.
- **Don't** usar sombras, cantos arredondados, texto em gradiente ou emoji como ícone.
- **Don't** usar o violeta como decoração.
