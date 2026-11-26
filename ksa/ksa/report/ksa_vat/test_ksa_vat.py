from unittest.mock import patch

from frappe.tests import UnitTestCase

from ksa.ksa.report.ksa_vat import ksa_vat


class TestKsaVatTaxAmount(UnitTestCase):
	def get_all(self, tax_rows, detail_rows):
		"""Stand-in for frappe.get_all that answers the two queries get_tax_amount makes."""
		calls = []

		def fake(doctype, filters=None, pluck=None, **kwargs):
			calls.append((doctype, filters))
			return tax_rows if doctype.endswith("Taxes and Charges") else detail_rows

		return fake, calls

	def test_the_amount_comes_from_the_item_wise_tax_detail_rows_of_the_line(self):
		fake, calls = self.get_all(["TAX-1"], [15.0, 2.5])

		with patch.object(ksa_vat.frappe, "get_all", fake):
			amount = ksa_vat.get_tax_amount("ITEM-ROW-1", "VAT 15% - X", "Sales Invoice", "SINV-1")

		self.assertEqual(amount, 17.5)
		detail_call = calls[1]
		self.assertEqual(detail_call[0], "Item Wise Tax Detail")
		self.assertEqual(detail_call[1]["item_row"], "ITEM-ROW-1")
		self.assertEqual(detail_call[1]["tax_row"], ["in", ["TAX-1"]])
		self.assertEqual(detail_call[1]["parenttype"], "Sales Invoice")

	def test_a_line_without_tax_has_no_row_and_no_tax(self):
		fake, _ = self.get_all(["TAX-1"], [])

		with patch.object(ksa_vat.frappe, "get_all", fake):
			self.assertEqual(ksa_vat.get_tax_amount("ITEM-ROW-2", "VAT 15% - X", "Purchase Invoice", "PINV-1"), 0)

	def test_an_invoice_without_that_tax_account_costs_no_second_query(self):
		fake, calls = self.get_all([], [99.0])

		with patch.object(ksa_vat.frappe, "get_all", fake):
			self.assertEqual(ksa_vat.get_tax_amount("ITEM-ROW-3", "VAT 15% - X", "Sales Invoice", "SINV-2"), 0)

		self.assertEqual(len(calls), 1)
