import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import games
class Grids(unittest.TestCase):
    def test_grid_formats(self):
        for g,(n,m,b,bm,l) in games.GAMES.items():
            for _ in range(50):
                nums,bonus,name=games.generate(g)
                self.assertEqual(len(set(nums)),n)
                self.assertTrue(all(1<=x<=m for x in nums))
                self.assertEqual(len(set(bonus)),b)
                self.assertTrue(all(1<=x<=bm for x in bonus))
                self.assertEqual(name,l)
    def test_keno(self):
        for n in range(4,11): self.assertEqual(len(games.generate("Keno",n)[0]),n)
        with self.assertRaises(ValueError):games.generate("Keno",11)
    def test_notice(self):
        self.assertIn("sans pouvoir prédictif",games.summary("Loto",*[ [1,2,3,4,5],[1],"Chance"]))
