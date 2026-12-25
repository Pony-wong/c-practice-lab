#include <stdio.h>

int main(void) {
    int w;
    scanf("%d", &w);
    if (w >= 20) {
        printf("too heavy\n");
    } else if (w <= 3) {
        printf("8\n");
    } else {
        printf("%d\n", 8 + (w - 3) * 2);
    }
    return 0;
}
