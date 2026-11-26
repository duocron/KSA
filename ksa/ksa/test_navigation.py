import json
import os

import frappe
from frappe.tests import IntegrationTestCase

APP = "ksa"
APP_FOLDER = frappe.get_app_path(APP)


def shipped(doctype_folder):
	"""Every record of one kind the app ships: (path, parsed json)."""
	found = []
	for root, _dirs, files in os.walk(APP_FOLDER):
		if os.path.basename(os.path.dirname(root)) != doctype_folder or "node_modules" in root:
			continue
		for name in files:
			if name.endswith(".json") and name[:-5] == os.path.basename(root):
				path = os.path.join(root, name)
				found.append((path, json.load(open(path))))
	return found


class TestNavigation(IntegrationTestCase):
	"""The Dock and the Sidebars of this app (Frappe v16 navigation): every entry must lead somewhere."""

	def setUp(self):
		if APP not in frappe.get_installed_apps():
			self.skipTest(f"{APP} is not installed on this site")

	def test_the_app_ships_one_dock_and_it_points_at_its_own_sidebars(self):
		docks = shipped("dock")
		self.assertEqual(len(docks), 1)
		own_sidebars = {doc["name"] for _path, doc in shipped("sidebar")}
		for item in docks[0][1]["items"]:
			self.assertEqual(item["link_type"], "Sidebar")
			self.assertIn(item["link_to"], own_sidebars)

	def test_a_module_has_one_sidebar(self):
		modules = [doc["module"] for _path, doc in shipped("sidebar")]
		self.assertEqual(len(modules), len(set(modules)), "two sidebars on one module: the desk resolves one per module")

	def test_every_sidebar_link_leads_to_a_record_that_exists(self):
		for _path, sidebar in shipped("sidebar"):
			self.assertTrue(frappe.db.exists("Module Def", sidebar["module"]), sidebar["module"])
			for item in sidebar["items"]:
				if item["type"] != "Link":
					continue
				self.assertTrue(
					frappe.db.exists(item["link_type"], item["link_to"]),
					f"{sidebar['name']} > {item['label']} -> {item['link_type']} {item['link_to']} does not exist",
				)

	def test_every_sidebar_has_a_home_that_opens_a_workspace_or_a_first_link(self):
		for _path, sidebar in shipped("sidebar"):
			first = sidebar["items"][0]
			self.assertEqual(first["type"], "Link", "a module opens on the first item of its sidebar")
