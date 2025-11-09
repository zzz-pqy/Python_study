import os
import pickle

#文件类
class FileStatus(object):#继承基类
    def save(self, Checkboard, who):
        fpath = input("请输入保存路径： ")
        file = open(fpath, "wb")
        pickle.dump(self,file)
        file.close()
    def load(self):
        fpath=input("请输入棋盘路径： ")
        if os.access(fpath, os.F_OK):
            file = open(fpath, "rb+")
            status = pickle.load(file)
            file.close()
            return status
        else:
            print("文件不存在！")
#文件类

#玩家类
class Player():
    number = 0
    def __init__(self,name = ''):
        if not name:
            Player.number+=1
            if Player.number==1:
                name = '白方下子'
            else:
                name = '黑方下子'
            self.name = name

    def play(self):
            t = input("请输入落子(x,y),现在由" + self.name + ":")
            return t

#棋盘类
class Borad():
    class Startus(object):
        NONE = 0
        WHITE = 1
        BLACK = 2
    def __init__(self,maxx = 10,maxy = 10):
        self.maxx = maxx
        self.maxy = maxy
        self.Checkboard = [[0]*maxy for i in range(maxx)]

    def hasChessman(self,xPoint,yPoint):
        return self.Checkboard[xPoint][yPoint] != Borad.Startus.NONE

    def downPawn(self,xPoint,yPoint,who):
        if self.hasChessman(self,xPoint,yPoint):
            print("该处已经有子，请重下：")
        else:
            self.Checkboard[xPoint][yPoint] = Borad.Startus.BLACK if who else Borad.Startus.WHITE
            return True


    def inRange(self, xPoint, yPoint):
        return 0 <= xPoint < self.maxx and 0 <= yPoint < self.maxy

    def checkFiveRow(self,xPoint, yPoint, xDir, yDir):
        count = 0
        t = self.Checkboard[xPoint][yPoint]
        x = xPoint
        y = yPoint
        while self.inRange(self, x, y) and t == self.Checkboard[x][y]:
            count += 1
            x += xDir
            y += yDir
        x, y = xPoint, yPoint
        while self.inRange(self, x, y) and t == self.Checkboard[x][y]:
            count += 1
            x -= xDir
            y -= yDir
        if count > 5:
            return True
        else:
            return False

    def isWin(self,xPoint,yPoint):
        Result1 = self.checkFiveRow(xPoint, yPoint, 1, 0)
        Result2 = self.checkFiveRow(xPoint, yPoint, 0, 1)
        Result3 = self.checkFiveRow(xPoint, yPoint, 1, 1)
        Result4 = self.checkFiveRow(xPoint, yPoint,1,-1)
        if Result1 or Result2 or Result3 or Result4:
            return True
        else:
            return False
    #显示棋盘
    def PrintCheckboard(self):
        print("         五子棋游戏           ")
        print("    0  一  二  三  四  五  六  七  八  九")
        qiType = ["空","黑","白"]
        for i in range(self.maxx):
            print(i,end = "")
            print(" ".join(qiType[x] for x in self.Checkboard[i]))


#游戏类
class Gobang(FileStatus):
    def __init__(self,checkboard,white,black):
        self.Checkboard = checkboard
        self.white = white
        self.black = black
        self.who = True

    def start(self):
        os.system('cls')
        self.PrintCheckboard()

        while True:
            t = (self.black if self.who else self.white).play()
            if t[0] == 'S':
                self.save()
                continue
            if t[0] == 'L':
                self.load()
                self.PrintCheckboard()
                continue
            t = t.split(',')
            if len(t) == 2:
                x = int(t[0])
                y = int(t[1])
                if self.Checkboard.downPawn(self,x,y,self.who):
                    os.system('cls')
                    self.PrintCheckboard()
                    if self.Checkboard.isWin(x,y):
                        print(self.black.name if self.who else self.white.name + '赢')
                        break
                    os.system('pause')
    def PrintCheckboard(self):
        self.Checkboard.PrintCheckboard()



if __name__=="__main__":
    t = Gobang(Borad(),Player(),Player())
    t.start()
