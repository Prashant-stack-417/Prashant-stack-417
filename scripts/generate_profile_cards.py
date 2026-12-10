import os, json, urllib.request, urllib.parse, datetime as dt, html
from pathlib import Path
TOKEN=os.environ["GH_TOKEN"]
USER="Prashant-stack-417"
def api(url, body=None):
    req=urllib.request.Request(url, data=json.dumps(body).encode() if body else None, headers={"Authorization":"Bearer "+TOKEN,"User-Agent":"profile-cards","Accept":"application/vnd.github+json","Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=45) as res: return json.load(res)
def gql(query, variables):
    result=api("https://api.github.com/graphql",{"query":query,"variables":variables})
    if result.get("errors"): raise RuntimeError(str(result["errors"]))
    return result["data"]
def card(title, rows, width=420):
    height=max(165, 55+25*len(rows))
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><title>{html.escape(title)}</title><rect x="0.5" y="0.5" width="{width-1}" height="{height-1}" rx="8" fill="#0D1117" stroke="#30363D"/><g font-family="Arial,sans-serif"><text x="22" y="30" font-size="19" font-weight="bold" fill="#E0202C">{html.escape(title)}</text>']
    for i,(label,value) in enumerate(rows):
        y=57+i*25
        out.append(f'<text x="22" y="{y}" font-size="14" fill="#C9D1D9">{html.escape(str(label))}</text><text x="{width-22}" y="{y}" text-anchor="end" font-size="14" font-weight="bold" fill="#C9D1D9">{html.escape(str(value))}</text>')
    return "".join(out)+"</g></svg>"
today=dt.datetime.now(dt.timezone.utc).date()
query="""query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){followers{totalCount} repositories(ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,first:100){nodes{stargazerCount languages(first:100){edges{size node{name}}}} pageInfo{hasNextPage}} contributionsCollection(from:$from,to:$to){totalCommitContributions totalPullRequestContributions totalIssueContributions contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
u=gql(query,{"login":USER,"from":str(today-dt.timedelta(days=364))+"T00:00:00Z","to":str(today)+"T23:59:59Z"})["user"]
repos=u["repositories"]["nodes"]
if u["repositories"]["pageInfo"]["hasNextPage"]: raise RuntimeError("Repository pagination required")
c=u["contributionsCollection"]
langs={}
for r in repos:
    for e in r["languages"]["edges"]: langs[e["node"]["name"]]=langs.get(e["node"]["name"],0)+e["size"]
total=sum(langs.values())
days=sorted((d["date"],d["contributionCount"]) for w in c["contributionCalendar"]["weeks"] for d in w["contributionDays"])
best=run=0
for date,count in days:
    run=run+1 if count else 0
    best=max(best,run)
current=0
for date,count in reversed(days):
    if date==str(today) and not count: continue
    if not count: break
    current+=1
cards={
"github-stats.svg":card("GitHub Stats · past year",[("Public repository stars",sum(r["stargazerCount"] for r in repos)),("Commits",c["totalCommitContributions"]),("Pull requests",c["totalPullRequestContributions"]),("Issues",c["totalIssueContributions"]),("Followers",u["followers"]["totalCount"])]),
"top-languages.svg":card("Top Languages · public repositories",[(k,f"{v/total:.1%}") for k,v in sorted(langs.items(),key=lambda kv:-kv[1])[:8]] or [("No language data","—")]),
"streak-stats.svg":card("Contribution Streak · past year",[("Total contributions",c["contributionCalendar"]["totalContributions"]),("Current streak",f"{current} days"),("Longest streak",f"{best} days")],495)}
Path("assets").mkdir(exist_ok=True)
for name,svg in cards.items(): Path("assets",name).write_text(svg,encoding="utf-8")
