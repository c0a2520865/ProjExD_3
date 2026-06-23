import os
import random
import sys
import time
import math
import pygame as pg

WIDTH = 1100  # ゲームウィンドウの幅
HEIGHT = 650  # ゲームウィンドウの高さ
NUM_OF_BOMBS = 5
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def check_bound(obj_rct: pg.Rect) -> tuple[bool, bool]:
    """
    オブジェクトが画面内or画面外を判定し，真理値タプルを返す関数
    戻り値：横方向，縦方向のはみ出し判定結果（画面内：True／画面外：False）
    """
    yoko, tate = True, True 
    if obj_rct.left < 0 or WIDTH < obj_rct.right:
        yoko = False
    if obj_rct.top < 0 or HEIGHT < obj_rct.bottom:
        tate = False
    return yoko, tate


class Bird:
    """
    ゲームキャラクター（こうかとん）に関するクラス
    """
    delta = {
        pg.K_UP: (0, -5),
        pg.K_DOWN: (0, +5),
        pg.K_LEFT: (-5, 0),
        pg.K_RIGHT: (+5, 0),
    }
    img0 = pg.transform.rotozoom(pg.image.load("fig/3.png"), 0, 0.9)
    img = pg.transform.flip(img0, True, False)
    imgs = {
        (+5, 0): img,
        (+5, -5): pg.transform.rotozoom(img, 45, 0.9),
        (0, -5): pg.transform.rotozoom(img, 90, 0.9),
        (-5, -5): pg.transform.rotozoom(img0, -45, 0.9),
        (-5, 0): img0,
        (-5, +5): pg.transform.rotozoom(img0, 45, 0.9),
        (0, +5): pg.transform.rotozoom(img, -90, 0.9),
        (+5, +5): pg.transform.rotozoom(img, -45, 0.9),
    }

    def __init__(self, xy: tuple[int, int]):
        self.img = __class__.imgs[(+5, 0)]
        self.rct: pg.Rect = self.img.get_rect()
        self.rct.center = xy
        self.dire = (+5, 0)  # 【機能4】こうかとんの現在の向き属性（デフォルト右）

    def change_img(self, num: int, screen: pg.Surface):
        self.img = pg.transform.rotozoom(pg.image.load(f"fig/{num}.png"), 0, 0.9)
        screen.blit(self.img, self.rct)

    def update(self, key_lst: list[bool], screen: pg.Surface):
        sum_mv = [0, 0]
        for k, mv in __class__.delta.items():
            if key_lst[k]:
                sum_mv[0] += mv[0]
                sum_mv[1] += mv[1]
        self.rct.move_ip(sum_mv)
        if check_bound(self.rct) != (True, True):
            self.rct.move_ip(-sum_mv[0], -sum_mv[1])
        if not (sum_mv[0] == 0 and sum_mv[1] == 0):
            self.img = __class__.imgs[tuple(sum_mv)]
            self.dire = tuple(sum_mv)  # 【機能4】移動した向きを記憶
        screen.blit(self.img, self.rct)



class Beam:
    """
    こうかとんが放つビームに関するクラス
    """
    def __init__(self, bird: "Bird"):
        """
        ビーム画像Surfaceを生成する
        引数 bird：ビームを放つこうかとん（Birdインスタンス）
        """
        self.img = pg.image.load(f"fig/beam.png")
        self.rct = self.img.get_rect()
        
        # こうかとんの最新の向き（dire）に合わせてビームの進む方向を決める
        vx, vy = bird.dire
        self.vx, self.vy = vx * 2, vy * 2  # スピードを調整
        
        # こうかとんの向いている方向に合わせて初期位置を設定
        self.rct.centerx = bird.rct.centerx + vx * 10
        self.rct.centery = bird.rct.centery + vy * 10

    def update(self, screen: pg.Surface):
        """
        ビームを速度ベクトルself.vx, self.vyに基づき移動させる
        引数 screen：画面Surface
        """
        # 👈 if文を取り除き、常に移動と描画を行う（画面外判定はmain関数に任せる）
        self.rct.move_ip(self.vx, self.vy)
        screen.blit(self.img, self.rct)

class Bomb:
    """
    爆弾に関するクラス
    """
    def __init__(self, color: tuple[int, int, int], rad: int):
        self.img = pg.Surface((2*rad, 2*rad))
        pg.draw.circle(self.img, color, (rad, rad), rad)
        self.img.set_colorkey((0, 0, 0))
        self.rct = self.img.get_rect()
        self.rct.center = random.randint(0, WIDTH), random.randint(0, HEIGHT)
        self.vx, self.vy = +5, +5

    def update(self, screen: pg.Surface):
        yoko, tate = check_bound(self.rct)
        if not yoko:
            self.vx *= -1
        if not tate:
            self.vy *= -1
        self.rct.move_ip(self.vx, self.vy)
        screen.blit(self.img, self.rct)


class Score:
    """
    【機能1】打ち落とした爆弾の数を表示するクラス
    """
    def __init__(self):
        self.fonto = pg.font.Font(None, 50)
        self.color = (0, 0, 255)  # 青色
        self.score = 0
        self.img = self.fonto.render(f"Score: {self.score}", True, self.color)
        self.rct = self.img.get_rect()
        self.rct.center = (100, HEIGHT - 50)

    def update(self, screen: pg.Surface):
        self.img = self.fonto.render(f"Score: {self.score}", True, self.color)
        screen.blit(self.img, self.rct)


class Explosion:
    """
    【機能3】爆弾撃ち落とし時の爆発エフェクトクラス
    """
    def __init__(self, bomb: Bomb):
        img_orig = pg.image.load("fig/explosion.gif")
        self.imgs = [
            img_orig,
            pg.transform.flip(img_orig, True, True)  # 上下左右反転
        ]
        self.rct = img_orig.get_rect()
        self.rct.center = bomb.rct.center
        self.life = 20  # 爆発表示時間（フレーム数）

    def update(self, screen: pg.Surface):
        self.life -= 1
        # lifeの値に応じて2枚の画像を交互に切り替える（パチパチさせる）
        if self.life > 0:
            img_idx = (self.life // 2) % 2
            screen.blit(self.imgs[img_idx], self.rct)


def main():
    pg.display.set_caption("たたかえ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))    
    bg_img = pg.image.load("fig/pg_bg.jpg")
    
    bird = Bird((300, 200))
    bombs = [Bomb((255, 0, 0), 10) for _ in range(NUM_OF_BOMBS)]
    
    beams = []       # 【機能2】複数ビーム管理用リスト
    explosions = []  # 【機能3】爆発エフェクト管理用リスト
    score = Score()  # 【機能1】スコアインスタンス生成

    clock = pg.time.Clock()
    tmr = 0
    
    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return
            if event.type == pg.KEYDOWN and event.key == pg.K_SPACE:
                # スペースキーが押されたらビームを生成してリストに追加
                beams.append(Beam(bird))            
        
        screen.blit(bg_img, [0, 0])
        
        # 1. こうかとんと爆弾の衝突判定（ゲームオーバー判定）
        for bomb in bombs:
            if bomb is not None and bird.rct.colliderect(bomb.rct):
                # ゲームオーバー画面の簡易テキスト表示（練習4の仕様）
                fonto = pg.font.Font(None, 80)
                txt = fonto.render("Game Over", True, (255, 0, 0))
                screen.blit(txt, [WIDTH // 2 - 150, HEIGHT // 2])
                bird.change_img(6, screen)
                pg.display.update()
                time.sleep(1)
                return
        
        # 2. ビームと爆弾の衝突判定
        for i, bomb in enumerate(bombs):
            for j, beam in enumerate(beams):
                if bomb is not None and beam is not None:
                    if beam.rct.colliderect(bomb.rct):
                        # 爆発エフェクトを発生させて追加
                        explosions.append(Explosion(bomb))
                        bombs[i] = None
                        beams[j] = None
                        score.score += 1  # スコアアップ

        # 3. リストのクリーンアップ（Noneの除外と画面外ビームの自動消去）
        bombs = [bomb for bomb in bombs if bomb is not None]
        beams = [beam for beam in beams if beam is not None and check_bound(beam.rct) == (True, True)]
        explosions = [exp for exp in explosions if exp.life > 0]
        
        # 4. 各種オブジェクトの移動・更新・描画
        key_lst = pg.key.get_pressed()
        bird.update(key_lst, screen)
        
        for beam in beams:
            beam.update(screen)
            
        for bomb in bombs:
            bomb.update(screen)
            
        for exp in explosions:
            exp.update(screen)
            
        score.update(screen)

        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()