import unittest

from contracts import Candidate, FieldPlan, RankedCandidate
from members.tv1_preprocessing import (
    DEFAULT_THRESHOLD,
    MAX_PLANS,
    AddressPreprocessor,
    build,
    compact,
    generate_abbreviations,
    normalize,
    remove_house_number,
)
from solution import Solution

CATALOG = {
    "street": (
        "Lý Thường Kiệt",
        "Đặng Xuân Phong",
        "3 Tháng 2",
        "Số 4A",
        "Số 8",
        "B5",
        "D3-5E",
        "Cách Mạng Tháng 8",
        "Trần Hưng Đạo",
        "Trấn Hưng Đạo",
        "Đinh Công Tráng",
        "Đinh Cõng Tráng",
        "Âu Cơ",
        "Hẻm Số 60 Đường Cách Mạng Tháng 8",
        "Dốc Tạp Phẩm",
    ),
    "ward": (
        "Diên Hồng",
        "Quy Nhơn",
        "Bồ Đề",
        "Hòa Cường",
        "Phố Hiến",
        "Phương Mai",
        "Phú Thuỷ",
        "Thành Đông",
        "Bến Thành",
    ),
    "province": (
        "Hồ Chí Minh",
        "Hà Nội",
        "Đà Nẵng",
        "Đồng Nai",
        "Gia Lai",
        "Khánh Hòa",
        "Hưng Yên",
        "Hải Phòng",
    ),
}


class Tv1PreprocessingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.processor = AddressPreprocessor(CATALOG)
        cls.prepare, cls.select = build(CATALOG)

    def test_normalize_and_compact(self):
        self.assertEqual(normalize("  Đà   Nẵng. "), "da nang")
        self.assertEqual(normalize("Hẻm 12/3B"), "hem 12/3b")
        self.assertEqual(compact("H.C.Minh"), "hcminh")
        self.assertEqual(compact("3/2"), "3/2")

    def test_remove_house_number_and_preserves_numbered_streets(self):
        known = self.processor._known_streets
        self.assertEqual(remove_house_number("268 Lý Thường Kiệt", known), "Lý Thường Kiệt")
        self.assertEqual(remove_house_number("74/59 B Đường Âu Cơ", known), "Âu Cơ")
        self.assertEqual(remove_house_number("Hẻm 103/4/2A Đường Lý Thường Kiệt", known), "Lý Thường Kiệt")
        self.assertEqual(remove_house_number("Ngách 155 Ngõ 189 Đường Âu Cơ", known), "Âu Cơ")
        self.assertEqual(remove_house_number("21 Số 4A", known), "Số 4A")
        self.assertEqual(remove_house_number("Đường số 8", known), "số 8")
        self.assertEqual(remove_house_number("Đường B5", known), "B5")
        self.assertEqual(remove_house_number("392 D3-5E", known), "D3-5E")
        self.assertEqual(remove_house_number("107 Đường 3 Tháng 2", known), "3 Tháng 2")
        self.assertEqual(remove_house_number("3 Thág 2", known), "3 Thág 2")
        self.assertEqual(
            remove_house_number("Hẻm Số 60 Đường Cách Mạng Tháng 8", known),
            "Hẻm Số 60 Đường Cách Mạng Tháng 8",
        )
        self.assertEqual(remove_house_number("Dốc Tạp Phẩm", known), "Dốc Tạp Phẩm")

    def test_ward_and_province_prefix_stripping(self):
        for raw, expected in (
            ("PQuy Nhơn", "Quy Nhơn"),
            ("PBồ Đề", "Bồ Đề"),
            ("PhườngHòa Cường", "Hòa Cường"),
            ("P.Phố Hiến", "Phố Hiến"),
            ("Phố Hiến", "Phố Hiến"),
            ("Phương Mai", "Phương Mai"),
            ("Thành Đông", "Thành Đông"),
        ):
            with self.subTest(ward=raw):
                self.assertEqual(self.processor.strip_field_prefix(raw, "ward")[0], expected)

        for raw, expected in (
            ("TKhánh Hòa", "Khánh Hòa"),
            ("TPĐà Nẵng", "Đà Nẵng"),
            ("Thành phốHồ Chí Minh", "Hồ Chí Minh"),
            ("TỉnhHưng Yên", "Hưng Yên"),
            ("TP.HCM", "HCM"),
            ("TPHCM", "HCM"),
        ):
            with self.subTest(province=raw):
                self.assertEqual(self.processor.strip_field_prefix(raw, "province")[0], expected)

    def test_exact_match_accented_priority_and_unaccented_collision(self):
        self.assertEqual(self.processor.exact_match("Trần Hưng Đạo", "street"), ["Trần Hưng Đạo"])
        self.assertEqual(self.processor.exact_match("Trấn Hưng Đạo", "street"), ["Trấn Hưng Đạo"])
        self.assertEqual(self.processor.exact_match("Đinh Cõng Tráng", "street"), ["Đinh Cõng Tráng"])
        self.assertEqual(self.processor.exact_match("Phú Thủy", "ward"), ["Phú Thuỷ"])

        plan = self.prepare("268 Tran Hung Dao, Dien Hong, Ho Chi Minh")[0]
        self.assertEqual(plan["street"].status, "unresolved")
        self.assertEqual({c.name for c in plan["street"].extra_candidates}, {"Trần Hưng Đạo", "Trấn Hưng Đạo"})
        self.assertEqual(plan["ward"], FieldPlan("resolved", query="dien hong", name="Diên Hồng"))
        self.assertEqual(plan["province"], FieldPlan("resolved", query="ho chi minh", name="Hồ Chí Minh"))

    def test_abbreviations_forward_mixed_ambiguous_and_bidirectional(self):
        abbrs = generate_abbreviations("Hồ Chí Minh")
        self.assertTrue({"hcm", "hcminh", "hchiminh"} <= abbrs)
        self.assertIn("3/2", generate_abbreviations("3 Tháng 2"))
        self.assertIn("cmt8", generate_abbreviations("Cách Mạng Tháng 8"))

        for raw in ("HCM", "H.C.M", "H.C.Minh", "HCMinh", "TP.HCM", "TPHCM"):
            with self.subTest(raw=raw):
                plan = self.prepare(f"268 LTK, Diên Hồng, {raw}")[0]
                self.assertEqual(plan["street"].status, "resolved")
                self.assertEqual(plan["street"].name, "Lý Thường Kiệt")
                self.assertEqual(plan["province"].status, "resolved")
                self.assertEqual(plan["province"].name, "Hồ Chí Minh")

        ambiguous_plan = self.prepare("268 LTK, Diên Hồng, ĐN")[0]
        self.assertEqual(ambiguous_plan["province"].status, "unresolved")
        self.assertEqual({c.name for c in ambiguous_plan["province"].extra_candidates}, {"Đà Nẵng", "Đồng Nai"})

        rev_catalog = {"street": ("LTK",), "ward": ("Diên Hồng",), "province": ("HCM",)}
        rev_prepare, _ = build(rev_catalog)
        rev_plan = rev_prepare("268 Lý Thường Kiệt, Diên Hồng, Hồ Chí Minh")[0]
        self.assertEqual(rev_plan["street"].status, "resolved")
        self.assertEqual(rev_plan["street"].name, "LTK")
        self.assertEqual(rev_plan["province"].status, "resolved")
        self.assertEqual(rev_plan["province"].name, "HCM")

    def test_empty_input(self):
        plans = self.prepare("   ")
        self.assertEqual(len(plans), 1)
        self.assertTrue(all(plans[0][f].status == "missing" for f in ("street", "ward", "province")))
        self.assertEqual(self.select([]), {"street": "", "ward": "", "province": ""})

    def test_segmentation_modes_and_plan_cap(self):
        plans_case2 = self.prepare("268 LTK H.C.Minh")
        self.assertEqual(len(plans_case2), 1)
        self.assertEqual(plans_case2[0]["street"].name, "Lý Thường Kiệt")
        self.assertEqual(plans_case2[0]["ward"].status, "missing")
        self.assertEqual(plans_case2[0]["province"].name, "Hồ Chí Minh")

        plans_prefix = self.prepare("268 LTK Phường Diên Hồng TP.HCM")
        self.assertEqual(len(plans_prefix), 1)
        self.assertEqual(plans_prefix[0]["street"].name, "Lý Thường Kiệt")
        self.assertEqual(plans_prefix[0]["ward"].name, "Diên Hồng")
        self.assertEqual(plans_prefix[0]["province"].name, "Hồ Chí Minh")

        plans_case3 = self.prepare("268 LTK Diên Hôg H.C.Mihn")
        self.assertGreaterEqual(len(plans_case3), 1)
        self.assertLessEqual(len(plans_case3), MAX_PLANS)
        self.assertTrue(
            any(
                p["street"].name == "Lý Thường Kiệt"
                and p["ward"].query == "dien hog"
                and p["province"].query == "h c mihn"
                for p in plans_case3
            )
        )

        plans_district = self.prepare("268 LTK, Phường Diên Hồng, Quận 10, TP.HCM, Việt Nam")
        self.assertEqual(plans_district[0]["ward"].name, "Diên Hồng")
        self.assertEqual(plans_district[0]["province"].name, "Hồ Chí Minh")

    def test_select_threshold_and_field_statuses(self):
        _, select = build(CATALOG, threshold=DEFAULT_THRESHOLD)
        plan = {
            "street": FieldPlan("resolved", query="ly thuong kiet", name="Lý Thường Kiệt"),
            "ward": FieldPlan("unresolved", query="dien hog"),
            "province": FieldPlan("missing"),
        }
        below = RankedCandidate(Candidate("Diên Hồng", "dien hong", retrieval_score=1.0), 0.39)
        self.assertEqual(
            select([(plan, {"ward": (below,)})]),
            {"street": "Lý Thường Kiệt", "ward": "", "province": ""},
        )
        at_threshold = RankedCandidate(Candidate("Diên Hồng", "dien hong", retrieval_score=0.1), 0.40)
        self.assertEqual(
            select([(plan, {"ward": (at_threshold,)})]),
            {"street": "Lý Thường Kiệt", "ward": "Diên Hồng", "province": ""},
        )

    def test_select_chooses_best_plan_without_over_splitting(self):
        plan_no_split = {
            "street": FieldPlan("unresolved", query="ly thuog kiet"),
            "ward": FieldPlan("missing"),
            "province": FieldPlan("resolved", query="ho chi minh", name="Hồ Chí Minh"),
        }
        plan_over_split = {
            "street": FieldPlan("unresolved", query="ly thuog"),
            "ward": FieldPlan("unresolved", query="kiet"),
            "province": FieldPlan("resolved", query="ho chi minh", name="Hồ Chí Minh"),
        }
        evaluated = [
            (
                plan_over_split,
                {
                    "street": (RankedCandidate(Candidate("Lý Thường Kiệt", "ly thuong kiet", 0.6), 0.62),),
                    "ward": (RankedCandidate(Candidate("Quy Nhơn", "quy nhon", 0.3), 0.45),),
                },
            ),
            (
                plan_no_split,
                {
                    "street": (RankedCandidate(Candidate("Lý Thường Kiệt", "ly thuong kiet", 0.8), 0.93),),
                },
            ),
        ]
        self.assertEqual(
            self.select(evaluated),
            {"street": "Lý Thường Kiệt", "ward": "", "province": "Hồ Chí Minh"},
        )

    def test_end_to_end_with_both_rerankers(self):
        cases = (
            ("355 ặng Xuân Phong, PQuy Nhơn, T Gia Lai", {"street": "Đặng Xuân Phong", "ward": "Quy Nhơn", "province": "Gia Lai"}),
            ("268 LTK H.C.Minh", {"street": "Lý Thường Kiệt", "ward": "", "province": "Hồ Chí Minh"}),
            ("268 LTK Diên Hôg H.C.Mihn", {"street": "Lý Thường Kiệt", "ward": "Diên Hồng", "province": "Hồ Chí Minh"}),
            ("268 LTK Phường Diên Hồng TP.HCM", {"street": "Lý Thường Kiệt", "ward": "Diên Hồng", "province": "Hồ Chí Minh"}),
            ("12 3/2, P. Bến Thành, Quận 1, TP. Hồ Chí Minh", {"street": "3 Tháng 2", "ward": "Bến Thành", "province": "Hồ Chí Minh"}),
            ("268 Lý Thường Kiệt, Quận 10, HCM", {"street": "Lý Thường Kiệt", "ward": "", "province": "Hồ Chí Minh"}),
            ("268 Lý Thường Kiệt, , HMC", {"street": "Lý Thường Kiệt", "ward": "", "province": "Hồ Chí Minh"}),
            ("74/59 B Đường Âu Cơ, PBồ Đề, TPHà Nội", {"street": "Âu Cơ", "ward": "Bồ Đề", "province": "Hà Nội"}),
            ("", {"street": "", "ward": "", "province": ""}),
        )
        for method in ("tv3", "tv4"):
            sol = Solution.from_catalog(CATALOG, method, k=20)
            for addr, expected in cases:
                with self.subTest(method=method, address=addr):
                    self.assertEqual(sol.process(addr), expected)


    def test_district_segments_do_not_fill_missing_fields(self):
        catalog = {**CATALOG, "province": (*CATALOG["province"], "Quảng Trị")}
        cases = (
            ("P. Quy Nhon, Quan 1, TP. Gia Lai", "", "Quy Nhơn", "Gia Lai"),
            ("12 Ly Thuong Kiet, P. Quy Nhon, Quan 1", "Lý Thường Kiệt", "Quy Nhơn", ""),
            ("12 Ly Thuong Kiet, Quan 10", "Lý Thường Kiệt", "", ""),
            ("Quan 1,", "", "", ""),
        )
        for method in ("tv3", "tv4"):
            sol = Solution.from_catalog(catalog, method, k=20)
            for address, street, ward, province in cases:
                with self.subTest(method=method, address=address):
                    self.assertEqual(sol.process(address), {
                        "street": street, "ward": ward, "province": province,
                    })


if __name__ == "__main__":
    unittest.main()
