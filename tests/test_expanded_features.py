import sys,unittest,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from scoring.expanded_features import derive,NUMERIC,CATEGORICAL
from fixtures import ticket
class ExpandedFeaturesTests(unittest.TestCase):
 def test_all_declared_features_present(self):
  x=derive(ticket(1),'In-Store');self.assertTrue(x['eligible']);self.assertFalse(set(NUMERIC+CATEGORICAL)-set(x))
 def test_tip_sign_and_bruto_denominator(self):
  t=ticket(1);x=derive(t,'In-Store');self.assertAlmostEqual(x['tip_gross_ratio'],2/15);self.assertEqual(x['tip_observed'],1)
 def test_void_ratios_and_empty_voids(self):
  t=ticket(1);x=derive(t,'In-Store');self.assertAlmostEqual(x['void_gross_ratio'],3/15);t['Voids']=[];y=derive(t,'In-Store');self.assertEqual(y['void_gross_ratio'],0);self.assertEqual(y['dominant_void_reason'],'NONE')
 def test_unknown_quantity_not_zero(self):
  t=ticket(1);t['ItemsSold'][0]['Quantity']=None;x=derive(t,'In-Store');self.assertIsNone(x['unit_count']);self.assertIsNone(x['void_unit_ratio'])
 def test_target_and_personal_fields_excluded(self):
  for key in ['discount_ratio','discount_amount','final_account','net_sales','EmployeeId','ManagerId','DateOfBirth','LoyaltyId']:self.assertNotIn(key,NUMERIC+CATEGORICAL)
 def test_missing_void_amount_not_zero(self):
  t=ticket(1);t['Voids'][0]['Amount']=None;x=derive(t,'In-Store');self.assertIsNone(x['void_gross_ratio']);self.assertEqual(x['void_amount_missing'],1)
if __name__=='__main__':unittest.main()
