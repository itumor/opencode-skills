#!/usr/bin/env python3
"""Lucid Standard Import: CAA lower MSK ZooKeeper -> KRaft options, 6 pages.
Pattern from ~/.claude/skills/lucid-aws-architecture-diagram/gen_options_deck_example.py.
python3 -I gen_msk_options.py > spec.json"""
import json

K8 = "https://raw.githubusercontent.com/kubernetes/community/master/icons/png/resources/labeled/"
IMG = {
    "apps": K8 + "deploy-128.png",
    "mm2": K8 + "pod-128.png",
    "user": K8 + "user-128.png",
    "terraform": "https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/png/terraform.png",
}
AWS = {"msk": "ArchAmazonManagedStreamingforApacheKafkaAWS2024", "eks": "ArchAmazonElasticKubernetesServiceAWS2024"}
INK = {"color": "#3A414A", "width": 2, "style": "solid"}
RED = {"color": "#C62828", "width": 2, "style": "dashed"}
GRN = {"color": "#1A7F37", "width": 2, "style": "solid"}
NOSTROKE = {"color": "#0000", "width": 0, "style": "solid"}
ICON, PITCH, CAPW = 72, 250, 210
X0, ROW1, ROW2 = 130, 260, 560
GREEN, BLUE, GREY, YEL, REDF = "#DFF5E1", "#DCEBFF", "#F2F3F5", "#FFF2CC", "#F8D7DA"
pages = []


class Page:
    def __init__(self, n, title):
        self.p, self.shapes, self.lines = f"p{n}", [], []
        pages.append({"id": self.p, "title": title, "shapes": self.shapes, "lines": self.lines})

    def text(self, i, x, y, w, h, html):
        self.shapes.append({"id": f"{self.p}_{i}", "type": "text", "boundingBox": {"x": x, "y": y, "w": w, "h": h}, "text": html})

    def title(self, head, sub):
        self.text("title", 40, 20, 1800, 90,
                  f'<p style="font-size:26px;text-align:left"><b>{head}</b><br><span style="font-size:15px">{sub}</span></p>')

    def zone(self, i, label, x, w, y=190, h=560, color="#1565C0"):
        self.shapes.append({"id": f"{self.p}_{i}", "type": "rectangleContainer", "boundingBox": {"x": x, "y": y, "w": w, "h": h},
                            "containerTitle": {"text": label},
                            "style": {"stroke": {"color": color, "width": 2, "style": "dashed"}}})

    def icon(self, i, kind, col, row, name, detail):
        x, y = X0 + col * PITCH, row
        sid = f"{self.p}_{i}"
        bb = {"x": x, "y": y, "w": ICON, "h": ICON}
        if kind in AWS:
            self.shapes.append({"id": sid, "type": "namedShape", "className": AWS[kind], "boundingBox": bb, "text": " "})
        else:
            self.shapes.append({"id": sid, "type": "image", "boundingBox": bb, "image": {"type": "image", "url": IMG[kind]}, "stroke": NOSTROKE})
        cap = f'<p style="font-size:12px;text-align:center"><span style="font-size:14px"><b>{name}</b></span><br>{detail}</p>'
        self.shapes.append({"id": sid + "t", "type": "text", "boundingBox": {"x": x + ICON // 2 - CAPW // 2, "y": y + ICON + 8, "w": CAPW, "h": 76}, "text": cap})
        return sid

    def arrow(self, i, a, b, pa=(1, 0.5), pb=(0, 0.5), label=None, stroke=INK, side="top", pos=0.5):
        l = {"id": f"{self.p}_L{i}", "lineType": "straight",
             "endpoint1": {"type": "shapeEndpoint", "style": "none", "shapeId": a, "position": {"x": pa[0], "y": pa[1]}},
             "endpoint2": {"type": "shapeEndpoint", "style": "arrow", "shapeId": b, "position": {"x": pb[0], "y": pb[1]}}}
        if stroke is not INK:
            l["stroke"] = stroke
        if label:
            l["text"] = [{"text": f'<span style="font-size:12px">{label}</span>', "position": pos, "side": side}]
        self.lines.append(l)

    def up(self, i, lower_icon, upper_icon, label=None, stroke=INK):
        self.arrow(i, lower_icon, upper_icon + "t", (0.5, 0), (0.5, 1), label, stroke, side="middle")

    def box(self, i, x, y, w, h, head, lines, fill, fs=13):
        body = "<br>".join(lines)
        self.shapes.append({"id": f"{self.p}_{i}", "type": "rectangle", "boundingBox": {"x": x, "y": y, "w": w, "h": h},
                            "text": f'<p style="font-size:{fs}px;text-align:center"><span style="font-size:16px"><b>{head}</b></span><br>{body}</p>',
                            "style": {"fill": {"type": "color", "color": fill}}})

    def three(self, y, impact, risk, first):
        self.box("impact", 60, y, 560, 230, "Downtime, data loss, time", impact, BLUE)
        self.box("risk", 680, y, 560, 230, "Load-bearing risk", risk, REDF)
        self.box("first", 1300, y, 560, 230, "First step", first, YEL)


# ------------------------------------------------------------ page 1: situation
p = Page(1, "1 Situation")
p.title("CAA MSK upgrade: lower is ZooKeeper on 2 AZs, upper is already KRaft",
        "COEXT-113611. Facts from read-only AWS CLI, kubectl and Terraform, 2026-12-16. Plan only, nothing changed.")
p.zone("dev", "LOWER dev, us-west-2, 2 AZs", 60, 480, h=520)
p.zone("uat", "LOWER UAT, us-west-2, 2 AZs", 580, 480, h=520)
p.zone("up", "UPPER stage + prod, eu-west-3, 3 AZs", 1100, 480, h=520, color="#2E7D32")
d1 = p.icon("dapp", "apps", 0, ROW1, "caa-int01", "24 apps, env<br>GENESIS_KAFKA_URL")
d2 = p.icon("dmsk", "msk", 0, ROW2, "aws0caadevmsk01", "3.9.x ZooKeeper, 2 brokers<br>155 topics, 1800 partitions")
u1 = p.icon("uapp", "apps", 2, ROW1, "caa-uat", "same app set,<br>same env var")
u2 = p.icon("umsk", "msk", 2, ROW2, "aws0caatestmsk01", "3.9.x ZooKeeper, 2 brokers<br>101 topics, 151 partitions")
s1 = p.icon("smsk", "msk", 4, ROW1, "aws11caastagemsk01", "3.9.x.kraft, 3 brokers<br>in place 09-16, took 4h10m")
s2 = p.icon("pmsk", "msk", 4, ROW2, "aws11caaprodmsk01", "3.9.x.kraft, 3 brokers<br>created on KRaft 09-29")
p.arrow("1", d1, d2, (0.5, 1), (0.5, 0))
p.arrow("2", u1, u2, (0.5, 1), (0.5, 0))
facts = [("Only target: 3.9.x.kraft", ["get-compatible-kafka-versions on both", "lower clusters; 4.x is not offered"]),
         ("In place needs 3 AZs", ["AWS ZK to KRaft guide: Standard brokers", "must span 3 AZs; lower has 2, subnets fixed"]),
         ("Dev MSK serves int01 only", ["kubectl: all 24 users in caa-int01;", "UAT MSK: the same apps in caa-uat"]),
         ("Little data", ["dev disk about 2%, UAT under 1%,", "no MSK Connect, no MSK Replicator"]),
         ("RF 2, min ISR 1", ["every broker holds every partition;", "config empty, so MSK 2-AZ defaults"]),
         ("pto-ref has no MSK", ["a rehearsal there needs a throwaway", "cluster; dev (int01 only) is cheaper"])]
for n, (h, l) in enumerate(facts):
    p.box(f"f{n}", 1620 + (n % 2) * 0, 190 + n * 92, 300, 82, h, l, GREY if n != 1 else REDF, 11)

# ------------------------------------------------------------ page 2: option A
p = Page(2, "2 Option A In place")
p.title("Option A: in-place KRaft switch (blocked on lower)",
        "What stage got: msk_kafka_version = \"3.9.x.kraft\". Same cluster, same URLs. AWS requires 3 AZs; lower has 2.")
p.zone("z", "LOWER dev or UAT (2 AZs)", 60, 1100, h=520, color="#C62828")
a1 = p.icon("app", "apps", 0, ROW1, "Apps", "unchanged URL")
a2 = p.icon("zk", "msk", 2, ROW1, "MSK 3.9.x ZooKeeper", "existing cluster")
a3 = p.icon("kr", "msk", 4, ROW1, "MSK 3.9.x.kraft", "same cluster, rolled<br>broker by broker")
a4 = p.icon("tf", "terraform", 2, ROW2, "Terraform / Atlantis", "UpdateClusterKafkaVersion")
p.arrow("1", a1, a2)
p.arrow("2", a2, a3, label="blocked: needs 3 AZs", stroke=RED)
p.up("3", a4, a2, "one tfvars line")
p.three(800, ["Downtime: none if clients retry, short blips per broker",
              "Data loss: none, same disks",
              "Time: 1.5-4 h per cluster (stage took 4h10m)"],
        ["Not possible on lower: 2 AZs, client subnets can't change",
         "One-way, no route back to ZooKeeper",
         "Would need a third AZ, which means a new cluster anyway"],
        ["None for lower", "Kept here because it is what stage got", "and why it does not repeat on lower"])

# ------------------------------------------------------------ page 3: option B
p = Page(3, "3 Option B Drain and flip")
p.title("Option B: new KRaft cluster, drain, copy stateful topics, flip",
        "The pick if lower keeps MSK. Dev plan = B without the copy step (int01 data starts empty, agreed 2026-12-16).")
p.zone("z", "LOWER dev (2 AZs)", 60, 1360, h=560)
b1 = p.icon("app", "apps", 0, ROW1, "1. caa-int01 apps", "stop producers,<br>drain consumers to 0 lag")
b2 = p.icon("old", "msk", 2, ROW1, "Old MSK ZooKeeper", "kept 7 days read-only<br>as rollback")
b3 = p.icon("mm2", "mm2", 3, ROW1, "2. MirrorMaker 2", "one-shot copy,<br>stateful topics only")
b4 = p.icon("new", "msk", 4, ROW1, "New MSK 3.9.x.kraft", "built before the window,<br>no downtime")
b5 = p.icon("tf", "terraform", 4, ROW2, "0. Terraform / Atlantis", "msk entry 02<br>next to 01")
b6 = p.icon("rd", "user", 0, ROW2, "3. Redeploy int01", "new GENESIS_KAFKA_URL,<br>consumers then producers")
p.arrow("1", b1, b2, label="drain")
p.arrow("2", b2, b3)
p.arrow("3", b3, b4)
p.up("4", b5, b4, "build")
p.up("5", b6, b1, "repoint")
p.three(860, ["Downtime: drain + copy + redeploy, about 1-2 h (estimate)",
              "Data loss: none if every group drains to 0 lag",
              "Time: prep 1-2 days, window 1-2 h"],
        ["A consumer not in the inventory is not drained",
         "and skips or replays events without notice",
         "Topic auto-create is off by default: copy the topic list"],
        ["Inventory topics and consumer groups on dev",
         "Ask: do int01 apps create topics at startup?",
         "MR: second MSK entry on 3.9.x.kraft"])

# ------------------------------------------------------------ page 4: option C
p = Page(4, "4 Option C Replicate")
p.title("Option C: replicate continuously, cut over per consumer group",
        "Smallest window, most moving parts. MSK Replicator needs IAM auth (to verify); lower is unauthenticated TLS, so MirrorMaker 2.")
p.zone("z", "LOWER dev (2 AZs)", 60, 1360, h=560)
c1 = p.icon("app", "apps", 0, ROW1, "Apps", "move one consumer group<br>at a time, producers last")
c2 = p.icon("old", "msk", 2, ROW1, "Old MSK ZooKeeper", "source")
c3 = p.icon("mm2", "mm2", 3, ROW1, "MirrorMaker 2", "identity names,<br>group offset sync")
c4 = p.icon("new", "msk", 4, ROW1, "New MSK 3.9.x.kraft", "target, in sync<br>for days")
c5 = p.icon("rev", "mm2", 3, ROW2, "Reverse MM2", "new to old,<br>rollback path")
p.arrow("1", c1, c2)
p.arrow("2", c2, c3, label="continuous")
p.arrow("3", c3, c4)
p.arrow("4", c4, c5, (0.5, 1), (1, 0.5), stroke=RED)
p.three(860, ["Downtime: minutes per consumer group",
              "Data loss: none if translated offsets match",
              "Time: 1-2 weeks including a rehearsal"],
        ["Offset translation: replays for non-idempotent consumers",
         "Loops if two-way replication is not one direction per topic",
         "A new component to run and remove again"],
        ["Canary topic + group on a test cluster",
         "Run MM2, compare record counts",
         "and committed offsets on both sides"])

# ------------------------------------------------------------ page 5: option D
p = Page(5, "5 Option D Recreate")
p.title("Option D: recreate and accept the loss",
        "Markuss's plain path. Fine for dev if its data is disposable; not what was asked for UAT.")
p.zone("z", "LOWER dev (2 AZs)", 60, 1100, h=520)
d1 = p.icon("app", "apps", 0, ROW1, "Apps", "repoint + redeploy")
d2 = p.icon("old", "msk", 2, ROW1, "Old MSK ZooKeeper", "destroyed after the switch")
d3 = p.icon("new", "msk", 4, ROW1, "New MSK 3.9.x.kraft", "starts empty")
d4 = p.icon("tf", "terraform", 4, ROW2, "Terraform / Atlantis", "new cluster")
p.arrow("1", d1, d2, label="old URL", stroke=RED)
p.arrow("2", d2, d3, label="nothing copied", stroke=RED)
p.up("3", d4, d3, "build")
p.three(800, ["Downtime: repoint + redeploy, about 1 h",
              "Data loss: everything on the old cluster",
              "Time: about 1 day per env"],
        ["Someone finds later that test data or offsets",
         "lived only in Kafka",
         "No drain means in-flight events are lost too"],
        ["Ask Zygimantas in writing:", "is dev and UAT Kafka data disposable?"])

# ------------------------------------------------------------ page 6: comparison + dev plan
p = Page(6, "6 Comparison and dev plan")
p.title("Comparison and the dev plan",
        "Dev decision 2026-12-16: recreate dev MSK on KRaft, drain first, start empty (B without the copy). Estimates until measured.")
rows = [
    ["", "A: in place", "B: drain + flip", "C: replicate", "D: recreate, accept loss"],
    ["Possible on lower", "No (2 AZs)", "Yes", "Yes", "Yes"],
    ["URLs change", "No", "Yes", "Yes", "Yes"],
    ["Downtime", "Blips", "About 1-2 h", "Minutes per group", "About 1 h"],
    ["Data loss", "None", "None if drained", "None if offsets map", "All"],
    ["Effort", "1 line", "1-2 days prep", "1-2 weeks", "1 day"],
    ["Main risk", "Blocked", "Missed consumer", "Offset translation", "Hidden state in Kafka"],
    ["Verdict", "Upper only", "Pick (dev: no copy)", "Too heavy for lower", "Only if data is disposable"],
]
fills = [GREY, REDF, GREEN, BLUE, YEL]
cells = []
for y, r in enumerate(rows):
    for x, v in enumerate(r):
        fill = "#CFD8DC" if y == 0 else (fills[x] if (x == 0 or y == 7) else "#FFFFFF")
        cells.append({"xPosition": x, "yPosition": y, "text": v, "style": {"fill": {"type": "color", "color": fill}}})
p.shapes.append({"id": "p6_table", "type": "table", "boundingBox": {"x": 60, "y": 150, "w": 1800, "h": 420},
                 "rowCount": len(rows), "colCount": 5, "cells": cells})
steps = [("1. Build", ["MR: msk entry 02 on 3.9.x.kraft", "next to 01, no downtime"]),
         ("2. Topics", ["copy topic list (no data) unless", "int01 apps create topics at startup"]),
         ("3. Window", ["stop producers, drain", "consumers to 0 lag"]),
         ("4. Switch", ["new GENESIS_KAFKA_URL,", "redeploy int01"]),
         ("5. Clean up", ["old cluster 7 days as rollback,", "then remove via Atlantis"])]
for n, (h, l) in enumerate(steps):
    p.box(f"s{n}", 60 + n * 370, 640, 330, 130, h, l, GREEN)
for n in range(4):
    p.arrow(f"s{n}", f"p6_s{n}", f"p6_s{n + 1}")
qs = [("Not verified", ["can a NEW KRaft cluster be created in 2 AZs?", "first apply shows it; else third subnet or E"]),
      ("Ask Zygimantas", ["do int01 apps create their topics?", "who redeploys int01, date for the window"]),
      ("Cost", ["2 extra kafka.m5.large for the 7-day overlap:", "Cost line + Jira approval before apply"]),
      ("Option E", ["int01 to the in-cluster gen-kafka pod", "(Kafka 4.1.2) and remove dev MSK"])]
for n, (h, l) in enumerate(qs):
    p.box(f"q{n}", 60 + n * 460, 840, 420, 120, h, l, YEL if n != 0 else REDF)

print(json.dumps({"version": 1, "pages": pages}, separators=(",", ":")))
