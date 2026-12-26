"""大きな数字の下の吹き出し「ひとこと答え」。それぞれの build.py が、文（関数）と見た目（CSS）をここから使う。
数字が変わると文も変わる。1行に収まる長さにする。
石油のページ（public/index.html）だけは、毎日 data.csv を読んで自分で書くので、同じ見た目と文がその中にもある"""

CSS = """
.ans{position:relative;width:fit-content;max-width:100%;box-sizing:border-box;margin:14px auto 0 0;padding:6px 16px;border-radius:20px;border:3px solid var(--ink);background:var(--panel);color:var(--ink);font-weight:900;font-size:clamp(17px,2vw,24px);line-height:1.5;word-break:keep-all;overflow-wrap:anywhere;z-index:2}
.ans::before{content:"";position:absolute;left:26px;top:-10px;width:14px;height:14px;background:inherit;border:solid var(--ink);border-width:3px 0 0 3px;transform:rotate(45deg)}
.hd .ans{font-size:clamp(15px,1.7vw,22px);margin-top:10px;padding:4px 14px}.hd .ans::before{left:-9px;top:50%;margin-top:-7px;border-width:0 0 3px 3px}"""

half = lambda x: int(x + .5)
ans = lambda text: f'<p class="ans">{text}</p>'

def kaikyo(usual):
    return ans(f"いつもは、<wbr>1週間に<wbr>{half(usual):,}隻。")

def nenkin(gain):
    a, b = ("へっても", "へらない") if gain < 0 else ("ふえても", "ふえない")
    return ans(f"{a}、年金は<wbr>すぐには{b}。")

def gaika(yen, year, spent, months):
    """外貨準備 yen が、その年の円買い介入 spent（同じ単位）の何回分か。介入が小さい年は回数が大きくなりすぎるので、輸入の月数で答える"""
    if spent and yen / spent <= 20:
        return ans(f"{year}年の円買い、<wbr>約{half(yen / spent)}回分。")
    return ans(f"輸入の約{half(months)}か月分。<wbr>目安は3か月分。")

def gas(now, month, avg):
    """その月の、過去5年の平均とくらべる。5%以内なら「ほぼ同じ」。平均がまだない月は何も出さない"""
    if month not in avg:
        return ""
    d, m = now / avg[month] - 1, int(month[5:])
    if abs(d) <= .05:
        return ans(f"いつもの{m}月と、<wbr>ほぼ同じ。")
    return ans(f"いつもの{m}月より、<wbr>約{half(abs(d) * 100)}%{'多い' if d > 0 else '少ない'}。")

def kome(n, target):
    return ans(f"{n}万トン。<wbr>国の目安" + ("に届いている。" if n >= target else f"の約{half(n / target * 10)}割。"))

def world(days):
    return ans(f"日本は{half(days)}日分。<wbr>目安は90日分。")

def sekai(rank, months):
    return ans(f"日本は{rank}番目。" + (f"<wbr>輸入の{half(months)}か月分。" if months else ""))

def gomi(years):
    """年数は「残り÷1年に埋める量」なので、埋める量が半分なら年数は2倍"""
    return ans(f"ごみを半分に<wbr>へらせたら、<wbr>約{half(years * 2)}年。")
