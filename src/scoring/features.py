"""Per-ticket feature extraction mirroring the reference SQL contract.
No cross-ticket state; channel names come from a separately versioned dimension.
"""
import hashlib,math
from datetime import date,datetime
from decimal import Decimal,ROUND_HALF_UP,InvalidOperation
from incremental.events import identity

def money(value):
 if value is None:return None
 try:
  result=Decimal(str(value)).quantize(Decimal('.0001'),rounding=ROUND_HALF_UP)
  if not result.is_finite() or abs(result)>=Decimal('1e16'):raise ValueError('DECIMAL(20,4) overflow')
  return result
 except (InvalidOperation,ValueError):raise ValueError('Invalid monetary value')
def total(values):
 values=[v for v in values if v is not None]
 return sum(values,Decimal(0)) if values else None

def extract(ticket,channel_name):
 identity(ticket)
 items=ticket['ItemsSold'] or [];payments=ticket['Payments'] or [];header=ticket['Discounts'] or [];taxes=ticket['Tax'] or []
 gross=total([money(i.get('GrossPrice')) for i in items]);sold=total([money(i.get('SoldPrice')) for i in items])
 line_discounts=[d for i in items for d in (i.get('Discounts') or [])];discounts=header+line_discounts
 discount=total([money(d.get('Amount')) for d in discounts]) or Decimal(0)
 header_discount=total([money(d.get('Amount')) for d in header]) or Decimal(0)
 paid=total([money(p.get('Amount')) for p in payments]);gratuity=total([money(p.get('Gratuity')) for p in payments])
 tax=total([money(t.get('Amount')) for t in taxes]) or Decimal(0);service=money(ticket.get('ServiceCharge')) or Decimal(0)
 account=sold-header_discount+tax+service if sold is not None else None
 assessable=bool(items and payments and paid is not None and gratuity is not None and sold is not None)
 reconciled=bool(assessable and abs(paid+gratuity-account)<=Decimal('.02'))
 eligible=bool(reconciled and account>0 and gross is not None and gross>0 and discount>=0 and discount<=gross+Decimal('.02') and not any(money(p.get('Amount')) is not None and money(p.get('Amount'))<0 for p in payments))
 result={'ticket_key':hashlib.sha256(f"{ticket['Id']}:{ticket['LocationId']}:{ticket['BusinessDate']}".encode()).hexdigest(),'eligible':eligible,'reconciled':reconciled,'gross':float(gross) if gross is not None else None,'discount_amount':float(discount),'final_account':float(account) if account is not None else None}
 if not eligible:return result
 categories={}
 for i in items:
  category=i.get('ItemMajorCatName') if i.get('ItemMajorCatName') is not None else 'UNKNOWN';categories.setdefault(category,[]).append(money(i.get('GrossPrice')))
 sums={k:total(v) for k,v in categories.items()};dominant=max(sums,key=lambda k:(sums[k] if sums[k] is not None else Decimal('-Infinity'),k))
 max_category=sums[dominant]
 cash=any(str(p.get('PayCatName','')).upper()=='CASH' for p in payments)
 card=any(p.get('IsCreditCard') is True for p in payments)
 other=any(p.get('IsCreditCard') is not True and str(p.get('PayCatName','')).upper()!='CASH' for p in payments)
 try:hour=str(datetime.fromisoformat(ticket['OpenTime'].replace('Z','+00:00')).hour)
 except (ValueError,TypeError,AttributeError):hour='UNKNOWN'
 try:traffic=float(ticket['TrafficCount'])
 except (ValueError,TypeError):traffic=None
 result.update({'BusinessDate':ticket['BusinessDate'],'LocationId':str(ticket['LocationId']),'channel_name':channel_name if channel_name is not None else 'UNKNOWN',
  'log_gross':math.log1p(float(gross)),'log_lines':math.log1p(len(items)),'item_line_count':len(items),'TrafficCount':traffic,
  'open_hour':hour,'day_of_week':str((date.fromisoformat(ticket['BusinessDate']).weekday()+1)%7+1),
  'payment_bits':''.join(str(int(x)) for x in [cash,card,other]),'category_count':len(categories),'dominant_category':dominant,
  'dominant_category_share':float((max_category/gross).quantize(Decimal('.00000001'),rounding=ROUND_HALF_UP)) if max_category is not None else None,
  'discount_ratio':float((((discount/gross).quantize(Decimal('.0000001'),rounding=ROUND_HALF_UP)*100).quantize(Decimal('.000001'),rounding=ROUND_HALF_UP)/100).quantize(Decimal('.000001'),rounding=ROUND_HALF_UP)),'has_discount':int(any(money(d.get('Amount')) is not None and money(d.get('Amount'))>0 for d in discounts))})
 return result
