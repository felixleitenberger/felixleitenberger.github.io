#!/usr/bin/env python3
"""
build.py – Liest fragen.md und generiert quiz.html

Verwendung:
    python3 build.py

Format von fragen.md:
    # Frage
    Fragetext hier

    + Richtige Antwort
      > Erklärung warum richtig

    - Falsche Antwort
      > Erklärung warum falsch
"""

import re, json, pathlib, sys

def parse_questions(md: str) -> tuple[str, str, list]:
    title, subtitle = "Biologie Quiz", ""
    questions = []

    # Titel und Untertitel aus den ersten zwei #-Zeilen
    header_lines = [l.strip() for l in md.split("\n") if l.startswith("# ")][:2]
    if header_lines:
        title = header_lines[0].lstrip("# ").strip()
    if len(header_lines) > 1:
        subtitle = header_lines[1].lstrip("# ").strip()

    # Fragen per --- trennen
    blocks = re.split(r"\n---\n", md)

    for block in blocks:
        lines = block.strip().split("\n")
        if not lines:
            continue

        # Fragetext: Zeilen nach "# Frage" bis zur ersten Antwort
        q_text = []
        answers = []
        in_question = False
        current_answer = None

        for line in lines:
            if line.strip() == "# Frage":
                in_question = True
                continue
            if in_question and not line.startswith(("+", "-", "  >", "> ")):
                if line.strip():
                    q_text.append(line.strip())
                continue
            if line.startswith("+ ") or line.startswith("- "):
                if current_answer:
                    answers.append(current_answer)
                correct = line.startswith("+ ")
                current_answer = {
                    "text": line[2:].strip(),
                    "correct": correct,
                    "explanation": ""
                }
                in_question = False
            elif (line.startswith("  > ") or line.startswith("> ")) and current_answer:
                explanation = line.lstrip(" >").strip()
                if current_answer["explanation"]:
                    current_answer["explanation"] += " " + explanation
                else:
                    current_answer["explanation"] = explanation

        if current_answer:
            answers.append(current_answer)

        q = " ".join(q_text).strip()
        if q and len(answers) >= 2:
            questions.append({"question": q, "answers": answers})

    return title, subtitle, questions


def build_html(title: str, subtitle: str, questions: list) -> str:
    q_json = json.dumps(questions, ensure_ascii=False, indent=2)

    # Fach + Jahrgangsstufe aus Untertitel parsen (Format: "Klasse 12 · Bayern G9")
    label_parts = subtitle.split("·") if subtitle else []
    label = " · ".join(p.strip() for p in label_parts) if label_parts else ""

    return f"""<!DOCTYPE html>
<html lang="de">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0">
  <title>{title}</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: #f2f2f7;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 24px 16px 48px;
      color: #1c1c1e;
    }}
    header {{ width: 100%; max-width: 680px; margin-bottom: 24px; }}
    .label {{
      font-size: 13px; font-weight: 600; letter-spacing: 0.06em;
      text-transform: uppercase; color: #8e8e93; margin-bottom: 4px;
    }}
    h1 {{ font-size: 28px; font-weight: 700; }}
    .progress-wrap {{ width: 100%; max-width: 680px; margin-bottom: 20px; }}
    .progress-meta {{
      display: flex; justify-content: space-between;
      font-size: 14px; color: #8e8e93; margin-bottom: 8px;
    }}
    .progress-bar-bg {{
      height: 6px; background: #e5e5ea; border-radius: 3px; overflow: hidden;
    }}
    .progress-bar-fill {{
      height: 100%; background: #30d158; border-radius: 3px; transition: width 0.4s ease;
    }}
    .card {{
      width: 100%; max-width: 680px; background: #fff;
      border-radius: 20px; padding: 28px 24px;
      box-shadow: 0 2px 16px rgba(0,0,0,0.08);
    }}
    .question-text {{ font-size: 19px; font-weight: 600; line-height: 1.45; margin-bottom: 28px; }}
    .answers {{ display: flex; flex-direction: column; gap: 12px; }}
    .answer-btn {{
      display: flex; align-items: flex-start; gap: 14px;
      background: #f2f2f7; border: 2px solid transparent;
      border-radius: 14px; padding: 16px; cursor: pointer;
      text-align: left; font-size: 16px; font-family: inherit;
      color: #1c1c1e; transition: background 0.15s, border-color 0.15s, transform 0.1s;
      -webkit-tap-highlight-color: transparent;
    }}
    .answer-btn:active {{ transform: scale(0.985); }}
    .answer-btn:disabled {{ cursor: default; }}
    .answer-letter {{
      flex-shrink: 0; width: 28px; height: 28px; border-radius: 50%;
      background: #e5e5ea; display: flex; align-items: center; justify-content: center;
      font-size: 13px; font-weight: 700; color: #3a3a3c;
      transition: background 0.15s, color 0.15s;
    }}
    .answer-text {{ flex: 1; line-height: 1.4; padding-top: 4px; }}
    .answer-btn.correct {{ background: #d1f2da; border-color: #30d158; }}
    .answer-btn.correct .answer-letter {{ background: #30d158; color: #fff; }}
    .answer-btn.wrong {{ background: #ffe5e7; border-color: #ff3b30; }}
    .answer-btn.wrong .answer-letter {{ background: #ff3b30; color: #fff; }}
    .answer-btn.dimmed {{ opacity: 0.4; }}
    .explanation {{
      display: none; margin-top: 20px; padding: 16px;
      border-radius: 14px; font-size: 15px; line-height: 1.55;
    }}
    .explanation.correct-exp {{ background: #d1f2da; color: #1a5c2a; }}
    .explanation.wrong-exp {{ background: #fff3cd; color: #664d03; }}
    .explanation.show {{ display: block; }}
    .explanation-label {{
      font-weight: 700; margin-bottom: 6px;
      font-size: 13px; text-transform: uppercase; letter-spacing: 0.05em;
    }}
    .next-btn {{
      display: none; width: 100%; margin-top: 20px; padding: 16px;
      background: #007aff; color: #fff; font-size: 17px; font-weight: 600;
      font-family: inherit; border: none; border-radius: 14px; cursor: pointer;
      transition: background 0.15s, transform 0.1s; -webkit-tap-highlight-color: transparent;
    }}
    .next-btn:active {{ transform: scale(0.98); background: #0062cc; }}
    .next-btn.show {{ display: block; }}
    #result-screen {{ display: none; width: 100%; max-width: 680px; text-align: center; }}
    .result-card {{
      background: #fff; border-radius: 20px; padding: 40px 24px;
      box-shadow: 0 2px 16px rgba(0,0,0,0.08);
    }}
    .result-emoji {{ font-size: 64px; margin-bottom: 16px; }}
    .result-score {{ font-size: 48px; font-weight: 800; margin-bottom: 8px; }}
    .result-label {{ font-size: 17px; color: #8e8e93; margin-bottom: 32px; }}
    .result-detail {{ font-size: 15px; color: #3a3a3c; line-height: 1.6; margin-bottom: 32px; }}
    .restart-btn {{
      padding: 16px 32px; background: #007aff; color: #fff;
      font-size: 17px; font-weight: 600; font-family: inherit; border: none; border-radius: 14px; cursor: pointer;
    }}
  </style>
</head>
<body>
  <header>
    <div class="label">{label}</div>
    <h1>{title}</h1>
  </header>
  <div id="quiz-screen">
    <div class="progress-wrap">
      <div class="progress-meta">
        <span id="progress-text"></span>
        <span id="score-text"></span>
      </div>
      <div class="progress-bar-bg">
        <div class="progress-bar-fill" id="progress-fill" style="width:0%"></div>
      </div>
    </div>
    <div class="card">
      <div class="question-text" id="question-text"></div>
      <div class="answers" id="answers"></div>
      <div class="explanation" id="explanation">
        <div class="explanation-label" id="explanation-label"></div>
        <div id="explanation-text"></div>
      </div>
      <button class="next-btn" id="next-btn" onclick="nextQuestion()">Weiter</button>
    </div>
  </div>
  <div id="result-screen">
    <div class="result-card">
      <div class="result-emoji" id="result-emoji"></div>
      <div class="result-score" id="result-score"></div>
      <div class="result-label" id="result-label"></div>
      <div class="result-detail" id="result-detail"></div>
      <button class="restart-btn" onclick="restart()">Nochmal versuchen</button>
    </div>
  </div>
  <script>
    const questions = {q_json};

    let current = 0, score = 0, answered = false;

    function shuffle(arr) {{
      return arr.map(a => [Math.random(), a]).sort((a,b) => a[0]-b[0]).map(a => a[1]);
    }}

    function loadQuestion() {{
      answered = false;
      const q = questions[current];
      const total = questions.length;
      document.getElementById('progress-text').textContent = `Frage ${{current+1}} von ${{total}}`;
      document.getElementById('score-text').textContent = `${{score}} richtig`;
      document.getElementById('progress-fill').style.width = `${{(current/total)*100}}%`;
      document.getElementById('question-text').textContent = q.question;
      const exp = document.getElementById('explanation');
      exp.className = 'explanation';
      document.getElementById('next-btn').className = 'next-btn';
      const container = document.getElementById('answers');
      container.innerHTML = '';
      const shuffled = shuffle(q.answers);
      const letters = ['A','B','C','D'];
      shuffled.forEach((answer, i) => {{
        const btn = document.createElement('button');
        btn.className = 'answer-btn';
        btn.innerHTML = `<div class="answer-letter">${{letters[i]}}</div><div class="answer-text">${{answer.text}}</div>`;
        btn.onclick = () => selectAnswer(btn, answer, shuffled);
        container.appendChild(btn);
      }});
    }}

    function selectAnswer(btn, answer, allAnswers) {{
      if (answered) return;
      answered = true;
      const allBtns = document.querySelectorAll('.answer-btn');
      allBtns.forEach(b => b.disabled = true);
      const exp = document.getElementById('explanation');
      const expLabel = document.getElementById('explanation-label');
      const expText = document.getElementById('explanation-text');
      if (answer.correct) {{
        btn.classList.add('correct');
        allBtns.forEach(b => {{ if (b !== btn) b.classList.add('dimmed'); }});
        score++;
        document.getElementById('score-text').textContent = `${{score}} richtig`;
        exp.className = 'explanation correct-exp show';
        expLabel.textContent = 'Richtig!';
      }} else {{
        btn.classList.add('wrong');
        allBtns.forEach(b => {{
          if (b !== btn) {{
            const idx = Array.from(allBtns).indexOf(b);
            allAnswers[idx]?.correct ? b.classList.add('correct') : b.classList.add('dimmed');
          }}
        }});
        exp.className = 'explanation wrong-exp show';
        expLabel.textContent = 'Leider falsch.';
      }}
      expText.textContent = answer.explanation;
      const nextBtn = document.getElementById('next-btn');
      nextBtn.textContent = current < questions.length - 1 ? 'Weiter' : 'Ergebnis anzeigen';
      nextBtn.className = 'next-btn show';
    }}

    function nextQuestion() {{
      current++;
      if (current < questions.length) {{ loadQuestion(); }}
      else {{ showResult(); }}
    }}

    function showResult() {{
      document.getElementById('quiz-screen').style.display = 'none';
      document.getElementById('result-screen').style.display = 'block';
      const total = questions.length;
      const pct = Math.round((score/total)*100);
      const [emoji, label, detail] = pct === 100
        ? ['🎉','Perfekt!', `Alle ${{total}} Fragen richtig!`]
        : pct >= 66
        ? ['👍','Gut gemacht!', `${{score}} von ${{total}} richtig. Schau dir die falschen Antworten nochmal an.`]
        : pct >= 33
        ? ['📚','Noch Luft nach oben.', `${{score}} von ${{total}} richtig. Diese Themen nochmals wiederholen.`]
        : ['💪','Weitermachen!', `${{score}} von ${{total}} richtig. Nochmal durchgehen hilft!`];
      document.getElementById('result-emoji').textContent = emoji;
      document.getElementById('result-score').textContent = `${{score}} / ${{total}}`;
      document.getElementById('result-label').textContent = label;
      document.getElementById('result-detail').textContent = detail;
    }}

    function restart() {{
      current = 0; score = 0;
      document.getElementById('quiz-screen').style.display = 'block';
      document.getElementById('result-screen').style.display = 'none';
      loadQuestion();
    }}

    loadQuestion();
  </script>
</body>
</html>"""


def main():
    md_path = pathlib.Path("fragen.md")
    out_path = pathlib.Path("quiz.html")

    if not md_path.exists():
        print("❌  fragen.md nicht gefunden.")
        sys.exit(1)

    md = md_path.read_text(encoding="utf-8")
    title, subtitle, questions = parse_questions(md)

    if not questions:
        print("❌  Keine Fragen gefunden. Bitte fragen.md prüfen.")
        sys.exit(1)

    html = build_html(title, subtitle, questions)
    out_path.write_text(html, encoding="utf-8")
    print(f"✅  quiz.html erstellt – {len(questions)} Frage(n) aus fragen.md")


if __name__ == "__main__":
    main()
