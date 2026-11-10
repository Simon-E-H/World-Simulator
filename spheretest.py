import pygame
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *

def main():
    pygame.init()
    display = (800, 600)
    pygame.display.set_mode(display, DOUBLEBUF | OPENGL)
    pygame.display.set_caption("Simple Sphere")

    gluPerspective(45, (display[0] / display[1]), 0.1, 50.0)
    glTranslatef(0.0, 0.0, -5)
    glEnable(GL_DEPTH_TEST)

    clock = pygame.time.Clock()
    angle = 0

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        glPushMatrix()
        glRotatef(angle, 0, 1, 0)       # spin around Y axis
        glRotatef(20, 1, 0, 0)          # slight tilt

        quad = gluNewQuadric()
        glColor3f(0.2, 0.6, 1.0)        # blue
        gluSphere(quad, 1.0, 32, 32)    # radius, slices, stacks
        gluDeleteQuadric(quad)

        glPopMatrix()

        pygame.display.flip()
        clock.tick(60)
        angle += 0.5

    pygame.quit()

if __name__ == "__main__":
    main()