#include <stdio.h>

int next(void) {
    static int n = 0;
    n += 2;
    return n;
}

int main(void) {
    next();
    next();
    printf("%d\n", next());
    return 0;
}
