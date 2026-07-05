# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

from genlayer import *
import json

MAX_ROUNDS = 6


class NegotiationTable(gl.Contract):
    negotiations: TreeMap[str, str]
    negotiation_count: bigint

    def __init__(self) -> None:
        self.negotiation_count = bigint(0)

    def _mediate(self, subject: str, offer_log: str) -> dict:
        def mediate() -> str:
            task = (
                "You are a neutral negotiation mediator between two parties.\n\n"
                "SUBJECT OF NEGOTIATION: " + subject + "\n\n"
                "OFFER HISTORY (chronological, most recent last):\n" + offer_log + "\n\n"
                "Decide whether the two most recent offers from each side are now close enough\n"
                "to be considered a workable deal, and suggest a fair compromise to help close\n"
                "the gap if not.\n"
                "Return ONLY a JSON object:\n"
                "{\"compatible\": false, \"suggested_compromise\": \"one or two sentences\", \"reasoning\": \"one sentence\"}\n\n"
                "Rules:\n"
                "- compatible: boolean, true only if the latest offers are effectively a match\n"
                "- suggested_compromise: a concrete middle-ground proposal both sides could accept\n"
                "- reasoning: one sentence explaining the assessment\n"
                "Return ONLY the JSON, no other text."
            )
            raw = gl.nondet.exec_prompt(task)
            raw = raw.strip()
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            raw = raw.strip()
            start = raw.find("{")
            end = raw.rfind("}") + 1
            if start >= 0 and end > start:
                raw = raw[start:end]
            parsed = json.loads(raw)
            return json.dumps({
                "compatible": bool(parsed.get("compatible", False)),
                "suggested_compromise": str(parsed.get("suggested_compromise", "")),
                "reasoning": str(parsed.get("reasoning", "")),
            })

        result_str = gl.eq_principle.prompt_comparative(
            mediate,
            principle="The compatible field must match exactly between validators.",
        )
        return json.loads(result_str)

    @gl.public.write
    def create_negotiation(
        self,
        party_a: str,
        party_b: str,
        subject: str,
        opening_offer: str,
    ) -> None:
        offer_log = "Round 1 - " + party_a + ": " + opening_offer

        negotiation_id = str(int(self.negotiation_count))
        self.negotiations[negotiation_id] = json.dumps({
            "id": negotiation_id,
            "party_a": party_a,
            "party_b": party_b,
            "subject": subject,
            "round": 1,
            "max_rounds": MAX_ROUNDS,
            "offer_log": offer_log,
            "status": "ACTIVE",
            "suggested_compromise": "",
            "final_terms": None,
        })
        self.negotiation_count = bigint(int(self.negotiation_count) + 1)

    @gl.public.write
    def submit_offer(self, negotiation_id: str, party: str, offer_text: str) -> None:
        raw = self.negotiations.get(negotiation_id, None)
        if raw is None:
            raise gl.vm.UserError("[EXPECTED] Negotiation not found")
        negotiation = json.loads(raw)

        if negotiation["status"] != "ACTIVE":
            raise gl.vm.UserError("[EXPECTED] Negotiation is not active")
        if party not in (negotiation["party_a"], negotiation["party_b"]):
            raise gl.vm.UserError("[EXPECTED] Only a party to the negotiation may submit an offer")
        if negotiation["round"] >= negotiation["max_rounds"]:
            raise gl.vm.UserError("[EXPECTED] Maximum number of rounds reached")

        new_round = negotiation["round"] + 1
        offer_log = negotiation["offer_log"] + "\nRound " + str(new_round) + " - " + party + ": " + offer_text

        result = self._mediate(negotiation["subject"], offer_log)

        negotiation["round"] = new_round
        negotiation["offer_log"] = offer_log
        negotiation["suggested_compromise"] = result["suggested_compromise"]

        if result["compatible"]:
            negotiation["status"] = "DEAL_REACHED"
            negotiation["final_terms"] = offer_text
        elif new_round >= negotiation["max_rounds"]:
            negotiation["status"] = "IMPASSE"

        self.negotiations[negotiation_id] = json.dumps(negotiation)

    @gl.public.write
    def accept_offer(self, negotiation_id: str, accepting_party: str, accepted_terms: str) -> None:
        raw = self.negotiations.get(negotiation_id, None)
        if raw is None:
            raise gl.vm.UserError("[EXPECTED] Negotiation not found")
        negotiation = json.loads(raw)

        if negotiation["status"] != "ACTIVE":
            raise gl.vm.UserError("[EXPECTED] Negotiation is not active")
        if accepting_party not in (negotiation["party_a"], negotiation["party_b"]):
            raise gl.vm.UserError("[EXPECTED] Only a party to the negotiation may accept")

        negotiation["status"] = "DEAL_REACHED"
        negotiation["final_terms"] = accepted_terms
        negotiation["offer_log"] += "\nDEAL ACCEPTED by " + accepting_party + ": " + accepted_terms
        self.negotiations[negotiation_id] = json.dumps(negotiation)

    @gl.public.view
    def get_negotiation(self, negotiation_id: str) -> str:
        data = self.negotiations.get(negotiation_id, None)
        if data is None:
            return json.dumps({"error": "Negotiation not found"})
        return data

    @gl.public.view
    def get_all_negotiations(self) -> str:
        all_negotiations = {}
        for i in range(int(self.negotiation_count)):
            nid = str(i)
            all_negotiations[nid] = json.loads(self.negotiations.get(nid, "{}"))
        return json.dumps(all_negotiations)

    @gl.public.view
    def get_total_negotiation_count(self) -> bigint:
        return self.negotiation_count
