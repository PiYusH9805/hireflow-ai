import unittest
from hireflow.agents.matching_agent import build_criteria
from hireflow.schemas.comparison import ComparisonCandidate
from hireflow.services.comparison_service import build_criteria_comparison


class RealCriteriaComparisonTests(unittest.TestCase):
    def test_comparison_displays_actual_skill_labels(self):
        job = {'required_skills': ['Python'], 'preferred_skills': ['Docker'], 'experience': 2}
        criteria = build_criteria(job)
        candidates = [ComparisonCandidate(application_id=1, candidate_label='Candidate 1', assessments=[])]
        result = build_criteria_comparison(candidates, criteria)
        self.assertEqual([entry.criterion_name for entry in result],
                         ['Python', 'Docker', 'At least 2 years of relevant experience'])
