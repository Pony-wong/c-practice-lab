#include <stdio.h>

struct Point {
    int x, y;
};

int main(void) {
    struct Point a = {1, 2};
    struct Point b = a;
    struct Point *p = &a;
    b.x = 9;
    p->y = 7;
    printf("%d %d %d %d\n", a.x, a.y, b.x, b.y);
    return 0;
}
