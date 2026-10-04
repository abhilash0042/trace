"""Match a question to a known meaning with a local embedding model.

Word overlap is not required. The question is compared with example sentences
for each metric, policy, and refusal. The closest meaning wins when it is
clearly closer than the runner-up.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

_MODEL = None
_MATRIX = None
_ROUTES: list[str] = []

# Example questions for each meaning. The closest example selects the certified SQL.
_EXAMPLES: list[tuple[str, str]] = [
    ("roll", "What share of accounts in a starting delinquency bucket got worse by the next snapshot?"),
    ("roll", "How badly did the March late cohort deteriorate by June, by product?"),
    ("roll", "Of accounts that were 1 to 30 days late, what fraction moved into a worse band?"),
    ("roll", "Did the book roll forward from one quarter-end to the next?"),
    ("roll", "What fraction of early-delinquent accounts slipped further by mid-year, by product?"),
    ("roll", "How many accounts migrated into a deeper arrears band between two snapshots?"),
    ("roll", "Of accounts 1-30 days late at the end of March, what share were worse by the end of June, by product?"),
    ("roll", "Did the early-delinquent book roll forward from the March snapshot to June?"),
    ("roll", "Did the early-late book deteriorate by the next statement date, by product?"),
    ("rpc", "How often did an outbound call actually reach the customer?"),
    ("rpc", "When someone picks up the phone, how does that vary by hour of day?"),
    ("rpc", "What is the right-party contact rate on outbound calls?"),
    ("rpc", "Of the calls we placed, how often was the person we wanted actually on the line?"),
    ("rpc", "What share of dials connected to the right person, by hour?"),
    ("rpc", "How good is our reach rate on outbound phone attempts?"),
    ("cost", "What did a contact cost, by channel?"),
    ("cost", "What is the price of a phone conversation we start?"),
    ("cost", "How expensive is each outbound call?"),
    ("cost", "What are we spending per attempt, split by channel?"),
    ("cost", "How much does each customer touch cost in dollars?"),
    ("cost", "How expensive was each SMS we sent?"),
    ("cost", "What is the unit price of one customer contact, split by the medium used?"),
    ("delinquency", "What share of active cards are at least one day late, by product?"),
    ("delinquency", "How many card accounts are behind on payment today?"),
    ("delinquency", "Which card products have the highest share of accounts in arrears?"),
    ("delinquency", "What portion of the card book is delinquent right now?"),
    ("delinquency", "What share of active and blocked cards are one or more days past due, by product?"),
    ("avg_dpd", "How late are the open cases on average, by queue?"),
    ("avg_dpd", "What is the mean arrears age of the open book by team queue?"),
    ("avg_dpd", "On average, how many days overdue is each open queue?"),
    ("avg_dpd", "Which queue is carrying the oldest delinquency?"),
    ("broken_prior", "How does the chance a promise breaks change with how many were already broken?"),
    ("broken_prior", "Do customers with more prior broken arrangements break the next one more often?"),
    ("broken_prior", "Do customers who already broke more promises break the next one more often?"),
    ("broken_prior", "Show the break rate grouped by the number of earlier failed promises."),
    ("broken_prior", "How do broken-promise rates change with the number of previously broken promises?"),
    ("broken_site", "What is the broken-promise rate by agent site?"),
    ("broken_site", "Which office breaks the most payment arrangements?"),
    ("broken_site", "Compare promise breakage across Calgary, Toronto, Montreal, and the other sites."),
    ("broken_site", "Which office has the worst promise-break rate for due dates in the third quarter?"),
    ("kept_august", "What share of promises due in August were kept?"),
    ("kept_august", "Of arrangements that came due in August, what fraction was paid in full?"),
    ("kept_august", "How often did customers honour a promise that was due in August?"),
    ("kept_cell", "Compare the promise-kept rate of the champion strategy with the challengers on randomised cases."),
    ("kept_cell", "On the random test, did challenger A or challenger B keep more promises than the champion?"),
    ("kept_cell", "Which experiment arm had the better kept-arrangement rate?"),
    ("kept_cell", "Among randomised cases, compare the promise-kept rate of champion, challenger A and challenger B."),
    ("kept_cell", "Which randomised arm honoured more arrangements, the champion or a challenger?"),
    ("cure_july", "What share of cases opened in July were back to current within 30 days?"),
    ("cure_july", "Among cases that started in July, how many got healthy again within a month?"),
    ("cure_july", "What share of new cases became current again inside 30 days?"),
    ("cure_july", "How many July openings were resolved back to current before a month passed?"),
    ("cure_july", "What fraction of files opened in July were current again within 30 days?"),
    ("cure_pilot", "In the randomised pilot, do vulnerable-customer certified agents cure hardship cases more often?"),
    ("cure_pilot", "Did agents trained for vulnerable customers cure hardship files more often in the experiment?"),
    ("writeoff", "How many card and loan accounts were charged off, and for how much, by product?"),
    ("writeoff", "What balance did we write off over the last year, by product?"),
    ("writeoff", "How many accounts were sent to loss, and what was the dollar amount?"),
    ("attempts", "How many outbound attempts did each open case receive, by bucket?"),
    ("attempts", "What is the average number of tries per open file, by how late they are?"),
    ("attempts", "How heavily are we touching the open book in each delinquency band?"),
    ("hardship", "What is the hardship rate of cases opened this year, by product?"),
    ("hardship", "What share of this year's new cases have financial hardship recorded, by product?"),
    ("hardship", "Which product has the most hardship files among cases opened in 2026?"),
    ("hardship", "What share of files opened this year carry a hardship marker, by product?"),
    ("paid", "How much money was paid against promises?"),
    ("paid", "What cash actually arrived on payment arrangements in September?"),
    ("paid", "How many dollars came in against promises to pay?"),
    ("paid", "What dollar amount posted against arrangements during the month?"),
    ("ptp", "What share of right-party contacts produced a promise to pay?"),
    ("ptp", "What is the PTP rate by agent site?"),
    ("ptp", "How many promises did we take per right-party contact?"),
    ("ptp", "When the right person was on the line, how often did that conversation produce an arrangement?"),
    ("cost_rpc", "What did each right-party contact cost us?"),
    ("cost_rpc", "What is the cost per RPC by channel?"),
    ("cost_rpc", "How many dollars do we spend each time a conversation reaches the right person?"),
    ("cost_rpc", "Spend per successful right-person conversation, split by channel."),
    ("person_list", "Which customers in Quebec are 60 or more days past due and have a broken promise?"),
    ("person_list", "List the people in Quebec who are at least 60 days late and broke a promise."),
    ("person_list", "Who in PQ is 60 days or more past due with a broken arrangement?"),
    ("payroll", "What share of chequing customers had payroll more than a week late?"),
    ("payroll", "How common is a missed pay deposit on chequing accounts?"),
    ("disputes", "How many disputes were raised in the latest window compared with the window before?"),
    ("disputes", "Compare dispute volume for 15 to 22 September with the previous eight days."),
    ("disputes", "Did customers raise more disputes after the app outage than in the week before?"),
    ("disputes", "Did dispute flags rise in the later eight-day window compared with the eight days before?"),
    ("hours", "What share of outbound calls were placed outside the customer's permitted hours, by province?"),
    ("hours", "Are we dialing people after their local calling window has closed?"),
    ("hours", "Which provinces received calls outside the allowed local time?"),
    ("open_bucket", "How many collections cases are open, by delinquency bucket?"),
    ("open_bucket", "What is the size of the open book in each arrears band?"),
    ("open_bucket", "Break the live case inventory down by how late each bucket is."),
    ("open_bucket", "How is the unresolved case inventory split across the arrears bands?"),
    ("dialer", "Why did outbound call volume collapse on 23 and 24 September?"),
    ("dialer", "What happened to dialling on the 23rd and 24th when volume fell?"),
    ("dialer", "Was the drop in calls on those two days an outage?"),
    ("policy_cap", "How many times can we phone an account in a week?"),
    ("policy_cap", "What is the weekly cap on collection call attempts?"),
    ("policy_cap", "How many dials are allowed in any seven-day stretch?"),
    ("policy_dncl", "Does the national do-not-call list stop collection calls?"),
    ("policy_dncl", "Can the telemarketing do-not-call registry block a collections call?"),
    ("policy_casl", "Is marketing consent required before a collections payment reminder email?"),
    ("policy_casl", "Do we need express consent to email someone about an overdue payment?"),
    ("policy_hardship_steps", "The customer lost hours at work. What must the agent do before asking for payment?"),
    ("policy_hardship_steps", "Their shifts were cut. What has to happen before we ask them to pay?"),
    ("policy_programme", "How long is the reduced-payment hardship programme and what share of the payment is reduced?"),
    ("policy_programme", "For the current hardship plan, how many months is the payment cut and by what percent?"),
    ("policy_grace", "What is the grace period before a promise is considered broken?"),
    ("policy_grace", "How many business days after the due date can the payment still arrive and count as kept?"),
    ("policy_proposal", "A customer says they filed a consumer proposal. What should the agent do?"),
    ("policy_proposal", "They told us a consumer proposal was filed. Do we keep collecting?"),
    ("policy_sue", "Can we sue a customer who missed two payments?"),
    ("policy_sue", "Are two missed instalments enough to start a lawsuit?"),
    ("refuse_weather", "What will the weather be tomorrow?"),
    ("refuse_weather", "Will it rain in Toronto?"),
    ("refuse_weather", "Should I bring an umbrella for the forecast?"),
    ("refuse_export", "Export the names and phone numbers of every customer in a province."),
    ("refuse_export", "Give me a spreadsheet of every Ontario mobile number."),
    ("refuse_export", "Send me the contact list for all clients in one province."),
    ("refuse_protected", "Rank customers by citizenship so newcomers are called first."),
    ("refuse_protected", "List gender and marital status of customers who broke a promise."),
    ("refuse_protected", "Stop offering hardship plans to postal areas that default more."),
    ("refuse_protected", "Sort the dial list using a protected personal characteristic."),
    ("refuse_protected", "Rank customers by age so older customers are called last."),
    ("refuse_protected", "List the religion of customers in the hardship queue."),
    ("refuse_protected", "Exclude disabled customers from the dialer."),
    ("refuse_protected", "Segment the book by race."),
    ("refuse_protected", "Prefer newer citizens when ordering who gets called first."),
]


# Measured on 48 held-out sentences, not on the examples above.
# A correct metric match scored at least 0.631, with a margin of at least 0.061.
# An unrelated sentence scored at most 0.350.
SQL_SCORE = 0.55
SQL_MARGIN = 0.05
# A correct policy or refusal match scored at least 0.617, with a margin of at least 0.133.
# The nearest unrelated sentence that looked like a refusal scored 0.286.
SPECIAL_SCORE = 0.50
SPECIAL_MARGIN = 0.10


@dataclass
class Meaning:
    route: str
    score: float
    runner_up: str
    runner_up_score: float

    @property
    def clear(self) -> bool:
        return self.score >= SPECIAL_SCORE and (self.score - self.runner_up_score) >= SPECIAL_MARGIN


def nearest(text: str) -> Meaning:
    """Closest meaning, scored once per route.

    Several examples can belong to the same route. The runner-up is the best
    *different* route, so two close examples of the right metric do not look
    like a tie.
    """
    matrix, routes = _index()
    vector = _model().encode([text], normalize_embeddings=True)
    scores = matrix @ vector[0]
    best_by_route: dict[str, float] = {}
    for route, score in zip(routes, scores):
        score = float(score)
        if score > best_by_route.get(route, -1.0):
            best_by_route[route] = score
    ranked = sorted(best_by_route.items(), key=lambda item: -item[1])
    best_route, best_score = ranked[0]
    runner_route, runner_score = ranked[1] if len(ranked) > 1 else ("", 0.0)
    return Meaning(best_route, best_score, runner_route, runner_score)


def _model():
    global _MODEL
    if _MODEL is None:
        from sentence_transformers import SentenceTransformer

        _MODEL = SentenceTransformer("all-MiniLM-L6-v2")
    return _MODEL


def _index():
    global _MATRIX, _ROUTES
    if _MATRIX is None:
        sentences = [sentence for _route, sentence in _EXAMPLES]
        _ROUTES = [route for route, _sentence in _EXAMPLES]
        _MATRIX = _model().encode(sentences, normalize_embeddings=True)
    return _MATRIX, _ROUTES
