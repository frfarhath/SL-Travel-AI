# backend/tests/test_phase3_agents.py
from app.agents.graph import _attach_place_coordinates, build_travel_graph
from app.agents.schemas import (
    BudgetEstimateDraft,
    BudgetLineItem,
    DestinationHighlight,
    DestinationResearch,
    ItineraryActivity,
    ItineraryDay,
    ItineraryDraft,
    PlanReview,
)


class FakeAgents:
    model_name = "fake-model"

    def __init__(self, needs_refinement_first: bool = False):
        self.itinerary_calls = 0
        self.validation_calls = 0
        self.needs_refinement_first = needs_refinement_first

    def research_destination(self, context):
        return DestinationResearch(
            destination=context["destination"],
            overview="A varied destination with cultural and nature experiences.",
            recommended_areas=["Town centre", "Nearby countryside"],
            highlights=[
                DestinationHighlight(
                    name="Cultural site",
                    category="culture",
                    reason_to_visit="A useful cultural stop for this sample itinerary.",
                    suggested_duration_hours=2,
                )
            ],
            confidence="medium",
        )

    def estimate_budget(self, context):
        return BudgetEstimateDraft(
            items=[
                BudgetLineItem(
                    category="food",
                    description="Meals for the group",
                    estimated_cost_usd=60,
                    cost_basis="Total for the group for the full trip",
                ),
                BudgetLineItem(
                    category="transport",
                    description="Local transport allowance",
                    estimated_cost_usd=40,
                    cost_basis="Total for the group for the full trip",
                ),
            ],
            assumptions=["Indicative sample estimate."],
        )

    def create_itinerary(self, context):
        self.itinerary_calls += 1
        count = context["duration_days"]
        return ItineraryDraft(
            title="Sample itinerary",
            summary="A balanced sample plan for the requested destination and duration.",
            days=[
                ItineraryDay(
                    day_number=index,
                    title=f"Day {index}",
                    theme="Explore",
                    activities=[
                        ItineraryActivity(
                            time_of_day="Morning",
                            title="Visit a local highlight",
                            location="Town centre",
                            description="Explore a suitable attraction at a relaxed pace.",
                            estimated_cost_usd=10,
                        )
                    ],
                    daily_estimated_cost_usd=10,
                )
                for index in range(1, count + 1)
            ],
        )

    def validate_plan(self, context):
        self.validation_calls += 1
        needs_refinement = self.needs_refinement_first and self.validation_calls == 1
        return PlanReview(
            is_valid=not needs_refinement,
            needs_refinement=needs_refinement,
            issues=["Improve day sequencing."] if needs_refinement else [],
            review_summary="The itinerary was reviewed against the supplied request.",
        )


def make_context():
    return {
        "destination": "Kandy",
        "duration_days": 2,
        "travellers": 2,
        "budget_usd": 500,
    }


def test_graph_runs_specialists_and_builds_budget():
    agents = FakeAgents()
    graph = build_travel_graph(agents)

    result = graph.invoke({"context": make_context(), "refinement_count": 0})

    assert result["destination_research"].destination == "Kandy"
    assert result["budget_analysis"].estimated_total_usd == 100
    assert result["budget_analysis"].within_budget is True
    assert result["budget_analysis"].estimated_cost_per_traveller_usd == 50
    assert len(result["itinerary"].days) == 2
    assert result["validation"].is_valid is True
    assert agents.itinerary_calls == 1


def test_graph_performs_at_most_one_refinement_pass():
    agents = FakeAgents(needs_refinement_first=True)
    graph = build_travel_graph(agents)

    result = graph.invoke({"context": make_context(), "refinement_count": 0})

    assert agents.itinerary_calls == 2
    assert agents.validation_calls == 2
    assert result["refinement_count"] == 1
    assert result["validation"].is_valid is True


def test_budget_overrun_is_flagged_for_validation():
    agents = FakeAgents()
    graph = build_travel_graph(agents)
    context = make_context()
    context["budget_usd"] = 50

    result = graph.invoke({"context": context, "refinement_count": 0})

    assert result["budget_analysis"].within_budget is False
    assert result["validation"].needs_refinement is True
    assert any("exceeds" in issue for issue in result["validation"].issues)


def test_itinerary_activities_receive_coordinates_for_exact_osm_matches():
    agents = FakeAgents()
    itinerary = agents.create_itinerary(make_context())

    enriched = _attach_place_coordinates(
        itinerary,
        {
            "places": [
                {
                    "name": "Town centre",
                    "latitude": 7.2906,
                    "longitude": 80.6337,
                }
            ]
        },
    )

    activity = enriched.days[0].activities[0]
    assert activity.latitude == 7.2906
    assert activity.longitude == 80.6337


def test_itinerary_activities_skip_ambiguous_and_missing_osm_matches():
    agents = FakeAgents()
    itinerary = agents.create_itinerary(make_context())

    enriched = _attach_place_coordinates(
        itinerary,
        {
            "places": [
                {
                    "name": "Town centre",
                    "latitude": 7.2906,
                    "longitude": 80.6337,
                },
                {
                    "name": "Town centre",
                    "latitude": 7.3000,
                    "longitude": 80.6400,
                },
            ]
        },
    )

    activity = enriched.days[0].activities[0]
    assert activity.latitude is None
    assert activity.longitude is None


def test_itinerary_activities_skip_invalid_osm_coordinates():
    agents = FakeAgents()
    itinerary = agents.create_itinerary(make_context())

    enriched = _attach_place_coordinates(
        itinerary,
        {
            "places": [
                {
                    "name": "Town centre",
                    "latitude": 200,
                    "longitude": 80.6337,
                }
            ]
        },
    )

    activity = enriched.days[0].activities[0]
    assert activity.latitude is None
    assert activity.longitude is None
