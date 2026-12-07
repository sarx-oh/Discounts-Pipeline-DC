import unittest,sys,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from scoring.features import extract
from fixtures import ticket
class FeatureTests(unittest.TestCase):
 def test_gross_not_multiplied_by_quantity_and_no_double_discount(self):
  t=ticket(1);t['ItemsSold'][0]['Quantity']=5
  f=extract(t,'In-Store');self.assertEqual(f['gross'],15);self.assertEqual(f['discount_amount'],3);self.assertAlmostEqual(f['discount_ratio'],.2);self.assertTrue(f['eligible']);self.assertEqual(f['payment_bits'],'010')
 def test_incomplete_and_negative_payment_excluded(self):
  t=ticket(1);t['Payments']=[];self.assertFalse(extract(t,'In-Store')['eligible'])
  t=ticket(1);t['Payments'][0]['Amount']=-1;self.assertFalse(extract(t,'In-Store')['eligible'])
 def test_invalid_money_rejected(self):
  t=ticket(1);t['ItemsSold'][0]['GrossPrice']='not-a-number'
  with self.assertRaises(ValueError):extract(t,'In-Store')
 def test_product_tie_uses_category_descending(self):
  t=ticket(1);t['ItemsSold'][0]['GrossPrice']=5;t['ItemsSold'][0]['SoldPrice']=3;t['ItemsSold'][0]['ItemMajorCatName']='A';t['ItemsSold'][1]['ItemMajorCatName']='Z';t['Payments'][0]['Amount']=10
  f=extract(t,'In-Store');self.assertEqual(f['dominant_category'],'Z');self.assertEqual(f['category_count'],2)
if __name__=='__main__':unittest.main()
