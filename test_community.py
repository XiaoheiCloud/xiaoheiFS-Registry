from community import aggregate
import unittest
def row(uid,stamp,stars,hidden=False):
 return dict(id=str(stamp),author=dict(login='user',databaseId=uid,__typename='User'),url='https://github.com',updatedAt=str(stamp),isMinimized=hidden,body='/rate '+str(stars)+'\nversion: 1.0.1\nOK',replies={'nodes':[dict(author=dict(login='x'),body='/rate 5')]})
class Reviews(unittest.TestCase):
 def test_counts(self):
  ledger={}
  originals=[row(i,100+i,1+i%5) for i in range(1,52)]
  new=row(1,300,5)
  rows=aggregate([new,*originals,new,row(80,400,8),row(81,500,5,True)],51,ledger)
  self.assertEqual(len(rows),51)
  self.assertEqual(rows[0]['stars'],5)
  self.assertEqual(rows[0]['version'],'1.0.1')
  self.assertEqual(len(aggregate(originals,51,ledger)),50)
  self.assertEqual(len(aggregate([*originals,row(2,401,1,True)],51,ledger)),49)
  self.assertEqual(aggregate([dict(new,body='hello')],50,ledger)[0]['stars'],0)

 def test_owner_rating_is_visible_but_unscored(self):
  comment=row(51,1,1)
  comment['body']='/rate 1\r\nversion: 1.1.1\r\n差评\r\n<img src="https://github.com/user-attachments/assets/foo" />'
  item,=aggregate([comment],51,{})
  self.assertEqual((item['stars'],item['owner_stars'],item['version']),(0,1,'1.1.1'))
  self.assertTrue(item['body'].startswith('差评'))
  self.assertIn('<img',item['body'])
  self.assertEqual(len(item['replies']),1)
  self.assertFalse(aggregate([dict(comment,isMinimized=True)],51,{}))
