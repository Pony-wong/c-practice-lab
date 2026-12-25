#include <stdio.h>

void add(int x) {
    x = x + 10;
    printf("%d ", x);
}

int main(void) {
    int x = 5;
    add(x);
    printf("%d\n", x);
    return 0;
}
