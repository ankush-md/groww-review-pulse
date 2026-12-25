"""Step 3. Explainer facts, read from the official pages on the date below and checked by hand.
The reviews decide WHICH fee is explained. The wording is fixed, because support text must not vary between runs."""
CHECKED = "26 Dec 2026"
P = ("Groww: Pricing", "https://groww.in/pricing"); FO = ("Groww: F&O pricing", "https://groww.in/pricing/futures-and-options")
HELP = ("Groww Help: charge for a delivery buy order", "https://groww.in/help/stocks,-f&o,-ipo-&-mtf/sx-pricing/what-is-the-charge-for-buy-order-delivery")
SEBI = ("SEBI Investor: Exit Load", "https://investor.sebi.gov.in/exit_load.html"); SFAQ = ("SEBI: FAQs for Mutual Fund Investors", "https://www.sebi.gov.in/sebi_data/faqfiles/sep-2024/1727242783639.pdf")
FACTS = {
 "brokerage": ("Brokerage, and why a trade costs more than the brokerage", [
  "Brokerage on stocks is 0.1% of the order value or ₹20, whichever is lower, with a ₹5 minimum.",
  "By that formula, orders from ₹200 to ₹5,000 are charged ₹5, and orders of ₹20,000 or more are charged ₹20.",
  "Brokerage applies to each executed order, so buying a stock and selling it later are charged separately.",
  "Futures and options are charged a flat ₹20 per executed order.",
  "Selling shares from a demat account also has a DP charge: ₹16.50 to Groww plus ₹3.50 to the depository (₹3.25 for women). Groww's part is ₹0 when the sale value is below ₹100.",
  "STT, stamp duty, exchange and SEBI charges are added separately. 18% GST applies to all of these fees except STT and stamp duty."], [P, FO]),
 "dp": ("DP charges on selling shares", [
  "A DP (Depository Participant) charge applies when shares are sold from a demat account.",
  "It is ₹16.50 to Groww plus ₹3.50 to the depository, per sell transaction. The depository part is ₹3.25 for women.",
  "Groww's part is ₹0 when the sale value is below ₹100.",
  "Intraday trades and buy orders have no DP charge.",
  "18% GST is added. Brokerage and government charges are separate."], [P, HELP]),
 "square_off": ("Auto square-off charges", [
  "Intraday positions still open at the cut-off are closed by Groww's system.",
  "Groww charges ₹50 for each position its system closes.",
  "18% GST is added to this charge.",
  "The normal brokerage and statutory charges on the trade also apply."], [P, FO]),
 "late": ("Delayed payment and shortfall charges", [
  "A delayed payment charge applies when money owed to Groww is paid late.",
  "For stocks it is 0.05% per day including GST, as simple interest compounded monthly.",
  "For futures and options it is 0.043% plus GST per day.",
  "Futures and options also have a cash shortfall charge of 0.038% plus GST per day."], [P, FO]),
 "mtf": ("MTF (Margin Trading Facility) charges", [
  "MTF lets an investor buy shares by paying part of the value, with Groww funding the rest.",
  "Interest is 14.95% a year on the funded amount.",
  "Brokerage is 0.1% of the order value per order.",
  "Pledging or unpledging shares costs ₹20 per ISIN per order.",
  "18% GST applies to brokerage, and statutory charges are separate."], [P, HELP]),
 "exit_load": ("Exit load on mutual funds", [
  "An exit load is a fee charged by the fund house when units are redeemed before a set period.",
  "It is a percentage of the redemption value and is taken from the amount paid out.",
  "Each scheme sets its own percentage and period in its scheme documents.",
  "It is charged by the fund house under the scheme's rules. It is not a Groww brokerage."], [SEBI, SFAQ]),
}
def explain(key):
    t, b, s = FACTS[key]
    assert len(b) <= 6 and len(s) == 2
    return dict(key=key, title=t, bullets=b, sources=[dict(title=a, url=u) for a, u in s], last_checked=CHECKED)
